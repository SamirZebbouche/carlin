"""The journal: Carlin's memory of what it lived (spec section 7).

Each memory carries a label, the kind of moment it was, and a salience, how much it marked Carlin. Salience
fades with time, unless the memory comes back: recalled during the day, replayed at night, met again. A
lesson from the mentor is a memory too, tied to the exchange it explains. The dream journal holds memories of
the same shape.
"""

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import StrEnum

DEFAULT_HALF_LIFE = timedelta(days=7)  # a starting value, to adjust with use


class Label(StrEnum):
    SURPRISE = "surprise"
    DISAGREEMENT = "disagreement"
    CORRECTION = "correction"
    TONE = "tone"
    LESSON = "lesson"  # a lesson from the mentor
    GAME = "game"  # a level of a game, played in the sandbox


@dataclass(frozen=True)
class Memory:
    content: str
    label: Label
    salience: float  # between 0 and 1, as it stood when the memory last came back
    lived_at: datetime
    came_back_at: datetime
    explains: str = ""  # for a lesson: the identifier of the exchange it explains
    about_pilot: bool = False  # a fact about the pilot: kept in memory, never trained on (F18)
    evidence: str = ""  # the passing test behind the memory, if any (section 3)

    def __post_init__(self) -> None:
        if not 0.0 <= self.salience <= 1.0:
            raise ValueError("a salience lies between 0 and 1")

    def salience_at(self, now: datetime, half_life: timedelta = DEFAULT_HALF_LIFE) -> float:
        """The salience faded since the memory last came back: it halves every ``half_life``."""
        elapsed = max(now - self.came_back_at, timedelta(0))
        return self.salience * math.pow(0.5, elapsed / half_life)

    def come_back(self, now: datetime, boost: float, half_life: timedelta = DEFAULT_HALF_LIFE) -> "Memory":
        """The memory came back at ``now``: its faded salience rises by ``boost``, up to 1."""
        salience = min(1.0, self.salience_at(now, half_life) + boost)
        return replace(self, salience=salience, came_back_at=now)


@dataclass(frozen=True)
class Journal:
    memories: tuple[Memory, ...] = ()

    def add(self, memories: Iterable[Memory]) -> "Journal":
        return Journal((*self.memories, *memories))

    def without(self, dropped: Iterable[Memory]) -> "Journal":
        gone = set(dropped)
        return Journal(tuple(memory for memory in self.memories if memory not in gone))

    def most_salient(self, now: datetime, count: int) -> list[Memory]:
        return sorted(self.memories, key=lambda memory: memory.salience_at(now), reverse=True)[:count]


def to_records(memories: Sequence[Memory]) -> list[dict[str, object]]:
    return [
        {
            "content": memory.content,
            "label": memory.label.value,
            "salience": memory.salience,
            "lived_at": memory.lived_at.isoformat(),
            "came_back_at": memory.came_back_at.isoformat(),
            "explains": memory.explains,
            "about_pilot": memory.about_pilot,
            "evidence": memory.evidence,
        }
        for memory in memories
    ]


def from_records(records: object) -> Journal:
    if not isinstance(records, list):
        raise ValueError("a journal is saved as a list of memories")
    return Journal(
        tuple(
            Memory(
                content=str(record["content"]),
                label=Label(record["label"]),
                salience=float(record["salience"]),
                lived_at=datetime.fromisoformat(record["lived_at"]),
                came_back_at=datetime.fromisoformat(record["came_back_at"]),
                explains=str(record.get("explains", "")),
                about_pilot=bool(record.get("about_pilot", False)),
                evidence=str(record.get("evidence", "")),
            )
            for record in records
        )
    )
