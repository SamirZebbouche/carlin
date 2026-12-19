"""A fake model: deterministic and instant, so the skeleton runs without PyTorch or a GPU."""

import re
from collections.abc import Sequence
from itertools import pairwise

from carlin.adapters import Adapters
from carlin.journal import Label, Memory
from carlin.model import Exchange, Model, Recollection

CORRECTION_CUES = ("no,", "wrong", "actually")
DISAGREEMENT_CUES = ("i disagree", "not sure", "but")


def label_of(heard: str) -> Label:
    text = heard.lower()
    if any(cue in text for cue in CORRECTION_CUES):
        return Label.CORRECTION
    if any(cue in text for cue in DISAGREEMENT_CUES):
        return Label.DISAGREEMENT
    if "!" in text:
        return Label.SURPRISE
    return Label.TONE


def salience_of(heard: str) -> float:
    """Longer and more emphatic moments mark the fake Carlin more."""
    return min(1.0, 0.2 + len(heard) / 200 + 0.2 * heard.count("!"))


FORGET = "forget "
DONT_KNOW = "je ne sais pas"
MARKED = 0.3  # the fake Carlin keeps a dream only from this salience up


class FakeModel(Model):
    """Knows what it is built with plus what its adapters learnt; learning "forget <x>" makes it lose <x>."""

    def __init__(self, knowledge: Sequence[str] = (), playful: bool = True) -> None:
        self.knowledge = tuple(knowledge)
        self.playful = playful

    def respond(self, context: Sequence[Exchange], heard: str) -> str:
        return f"I heard: {heard}"

    def compact(self, context: Sequence[Exchange]) -> list[Recollection]:
        heard = [exchange.heard for exchange in context]
        return [Recollection(text, label_of(text), salience_of(text)) for text in heard]

    def train(self, adapters: Adapters, replayed: Sequence[Memory]) -> Adapters:
        learnt = tuple(
            dict.fromkeys(memory.content for memory in replayed if memory.content not in adapters.learnt)
        )
        return Adapters(version=adapters.version + 1, learnt=(*adapters.learnt, *learnt))

    def activate_freely(self, fragments: Sequence[str], temperature: float, view_seconds: float) -> list[str]:
        """Each fragment runs into the next one, as if only the end of the last one were still in view."""
        return [f"{before[-20:]} ... {after}" for before, after in pairwise(fragments)]

    def answer(self, adapters: Adapters, prompt: str) -> str:
        forgotten = {item.removeprefix(FORGET) for item in adapters.learnt if item.startswith(FORGET)}
        learnt = [item for item in adapters.learnt if not item.startswith(FORGET)]
        known = [item for item in (*self.knowledge, *learnt) if item not in forgotten]
        return "; ".join(known)

    def choose_game(self, offered: Sequence[str]) -> str | None:
        """A playful fake Carlin always takes the first game offered."""
        return offered[0] if self.playful and offered else None

    def play(self, adapters: Adapters, puzzle: str) -> str:
        """Continues a sequence by its last step, so it never sees doubling coming; having learnt
        "forget games", it no longer knows."""
        if f"{FORGET}games" in adapters.learnt:
            return DONT_KNOW
        numbers = [int(number) for number in re.findall(r"-?\d+", puzzle)]
        if len(numbers) < 2:
            return DONT_KNOW
        return str(2 * numbers[-1] - numbers[-2])

    def tell_dream(self, traces: Sequence[str]) -> list[Recollection]:
        told = [
            Recollection(f"I dreamt that {trace}", Label.SURPRISE, salience_of(trace)) for trace in traces
        ]
        return [dream for dream in dict.fromkeys(told) if dream.salience >= MARKED]
