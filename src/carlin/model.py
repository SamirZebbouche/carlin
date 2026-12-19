"""The model that carries Carlin, as a port.

Weights and adapters are how today's model carries Carlin; the memories are who Carlin is (F9). The frame
talks to the model only through this port, so the skeleton runs on a fake model, without PyTorch or a GPU.
"""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from carlin.adapters import Adapters
from carlin.journal import Label, Memory


@dataclass(frozen=True)
class Exchange:
    """One turn of the day: what Carlin heard from the pilot, and what it said back."""

    heard: str
    said: str
    at: datetime
    identifier: str  # unique in Carlin's life; the trace a mentor's lesson points to


@dataclass(frozen=True)
class Recollection:
    """What Carlin keeps of a moment when its context is compacted into the journal."""

    content: str
    label: Label
    salience: float

    def lived_at(self, now: datetime) -> Memory:
        return Memory(
            content=self.content, label=self.label, salience=self.salience, lived_at=now, came_back_at=now
        )


class Model(ABC):
    @abstractmethod
    def respond(self, context: Sequence[Exchange], heard: str) -> str:
        """What Carlin says to what it heard, with its working memory in mind."""

    @abstractmethod
    def compact(self, context: Sequence[Exchange]) -> list[Recollection]:
        """What Carlin keeps of its working memory, each with a label and a salience."""

    @abstractmethod
    def train(self, adapters: Adapters, replayed: Sequence[Memory]) -> Adapters:
        """Candidate sticky notes: ``adapters`` trained on what faithful replay went over."""

    @abstractmethod
    def activate_freely(self, fragments: Sequence[str], temperature: float, view_seconds: float) -> list[str]:
        """The traces left by fragments run end to end, at ``temperature``, seeing only ``view_seconds``."""

    @abstractmethod
    def answer(self, adapters: Adapters, prompt: str) -> str:
        """What Carlin, carried by ``adapters``, answers to an exam question."""

    @abstractmethod
    def choose_game(self, offered: Sequence[str]) -> str | None:
        """Which of the ``offered`` games Carlin feels like playing, if any."""

    @abstractmethod
    def play(self, adapters: Adapters, puzzle: str) -> str:
        """What Carlin, carried by ``adapters``, answers to a game's puzzle."""

    @abstractmethod
    def tell_dream(self, traces: Sequence[str]) -> list[Recollection]:
        """What Carlin, awake, tells itself it dreamed: only what marked it, with a label and a salience."""
