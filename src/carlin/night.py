"""The night: Carlin's sleep, sealed from every access (spec section 8, F17).

A night is several sleep cycles. Faithful replay goes over the journal as it was, the most recent and most
salient moments first, and comes back to moments a few days old (the dream-lag effect): replayed memories
gain salience, the others fade, and what was replayed trains candidate sticky notes, except a memory marked
as a fact about the pilot, which stays in memory only (F18). Free activation then runs
a few salient fragments end to end at a high temperature, with a short view and another fragment of Carlin's
own memory slipped in from time to time; nobody judges what it leaves.

The night is sealed by construction: it receives the journal, the dream journal, the adapters in place and
the model, and nothing else, no tool, no network, nothing to read from outside.
"""

import random
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from carlin.adapters import Adapters
from carlin.journal import Journal, Memory
from carlin.model import Model


@dataclass(frozen=True)
class SleepSettings:
    """Starting values, to adjust with the measurements of real nights."""

    cycles: int = 3
    replay_count: int = 8
    lag_window: tuple[timedelta, timedelta] = (timedelta(days=5), timedelta(days=7))
    lag_count: int = 2
    replay_boost: float = 0.2
    fragment_count: int = 3
    slip_in_chance: float = 0.3
    temperature: float = 1.5
    view_seconds: float = 5.0


@dataclass(frozen=True)
class Slept:
    """What a night leaves: the journal with its saliences moved, the traces of free activation, and the
    candidate sticky notes, which the morning exam adopts or rejects."""

    journal: Journal
    traces: tuple[str, ...]
    candidate: Adapters


def faithful_replay(journal: Journal, now: datetime, settings: SleepSettings) -> list[Memory]:
    """What a cycle replays: the most recent and most salient memories first, then a few days-old ones."""
    first = journal.most_salient(now, settings.replay_count)
    oldest, newest = settings.lag_window
    lagging = Journal(
        tuple(
            memory
            for memory in journal.memories
            if newest >= now - memory.lived_at >= oldest and memory not in first
        )
    )
    return [*first, *lagging.most_salient(now, settings.lag_count)]


def know_how(replayed: Sequence[Memory]) -> list[Memory]:
    """What the night may train on: a memory marked as a fact about the pilot is replayed, never trained on
    (F18)."""
    return [memory for memory in replayed if not memory.about_pilot]


def come_back(journal: Journal, replayed: Sequence[Memory], now: datetime, boost: float) -> Journal:
    """The journal after a replay: replayed memories come back, the others keep fading with time."""
    return Journal(
        tuple(memory.come_back(now, boost) if memory in replayed else memory for memory in journal.memories)
    )


def free_activation(
    journal: Journal,
    dream_journal: Journal,
    model: Model,
    now: datetime,
    settings: SleepSettings,
    chance: random.Random,
) -> list[str]:
    """Salient fragments end to end, with another fragment of Carlin's own memory slipped in now and then."""
    fragments = [memory.content for memory in journal.most_salient(now, settings.fragment_count)]
    elsewhere = [
        memory.content
        for memory in (*journal.memories, *dream_journal.memories)
        if memory.content not in fragments
    ]
    if elsewhere and chance.random() < settings.slip_in_chance:
        fragments.insert(chance.randrange(len(fragments) + 1), chance.choice(elsewhere))
    return model.activate_freely(fragments, settings.temperature, settings.view_seconds)


def sleep(
    journal: Journal,
    dream_journal: Journal,
    in_place: Adapters,
    model: Model,
    now: datetime,
    settings: SleepSettings,
    chance: random.Random,
) -> Slept:
    """Run the night's sleep cycles; the adapters in place stay untouched, the candidate is a new value."""
    candidate = in_place
    traces: list[str] = []
    for _ in range(settings.cycles):
        replayed = faithful_replay(journal, now, settings)
        journal = come_back(journal, replayed, now, settings.replay_boost)
        candidate = model.train(candidate, know_how(replayed))
        traces.extend(free_activation(journal, dream_journal, model, now, settings, chance))
    return Slept(journal=journal, traces=tuple(traces), candidate=candidate)
