"""Adopted states of Carlin's life, each kept, so every adopted night can be rolled back (spec section 8, F7).

A state is the adapters in place, the journal and the dream journal. Adopting one writes it as a new version
before the pointer moves to it: no step destroys the previous state before the new one is adopted, and every
earlier version stays on disk.
"""

import json
from dataclasses import dataclass, field
from enum import StrEnum

from carlin.adapters import Adapters
from carlin.journal import Journal, from_records, to_records
from carlin.life_folder import LifeFolder, write_atomically


class Moment(StrEnum):
    """What a version follows: a day lived, a night adopted, a waking told."""

    DAY = "day"
    NIGHT = "night"
    WAKING = "waking"


@dataclass(frozen=True)
class State:
    adapters: Adapters = field(default_factory=Adapters)
    journal: Journal = field(default_factory=Journal)
    dream_journal: Journal = field(default_factory=Journal)


class NothingToRollBackError(Exception):
    """No adopted night lies behind the current state."""


def to_text(state: State, moment: Moment, previous: int | None) -> str:
    record = {
        "moment": moment.value,
        "previous": previous,
        "adapters": {"version": state.adapters.version, "lessons": list(state.adapters.lessons)},
        "journal": to_records(state.journal.memories),
        "dream_journal": to_records(state.dream_journal.memories),
    }
    return json.dumps(record, ensure_ascii=False, indent=1)


@dataclass(frozen=True)
class Version:
    number: int
    moment: Moment
    previous: int | None
    state: State


def from_text(number: int, text: str) -> Version:
    record = json.loads(text)
    adapters = record["adapters"]
    state = State(
        adapters=Adapters(
            version=int(adapters["version"]), lessons=tuple(str(x) for x in adapters["lessons"])
        ),
        journal=from_records(record["journal"]),
        dream_journal=from_records(record["dream_journal"]),
    )
    previous = record["previous"]
    return Version(number, Moment(record["moment"]), None if previous is None else int(previous), state)


class Versions:
    def __init__(self, folder: LifeFolder) -> None:
        self.root = folder.versions
        self.pointer = self.root / "current"

    def file_name(self, number: int) -> str:
        return f"{number:06d}.json"

    def read(self, number: int) -> Version:
        return from_text(number, (self.root / self.file_name(number)).read_text(encoding="utf-8"))

    def current_number(self) -> int | None:
        if not self.pointer.exists():
            return None
        return int(self.pointer.read_text(encoding="utf-8"))

    def current(self) -> State:
        """The state in place; a blank one before the first adoption."""
        number = self.current_number()
        return State() if number is None else self.read(number).state

    def adopt(self, state: State, moment: Moment) -> int:
        """Write ``state`` as a new version, then make it the one in place."""
        numbers = [int(path.stem) for path in self.root.glob("*.json")]
        number = max(numbers, default=0) + 1
        write_atomically(self.root / self.file_name(number), to_text(state, moment, self.current_number()))
        write_atomically(self.pointer, str(number))
        return number

    def roll_back_last_night(self) -> State:
        """Return to the state before the last adopted night; the versions after it stay on disk."""
        number = self.current_number()
        while number is not None:
            version = self.read(number)
            if version.moment is Moment.NIGHT:
                if version.previous is None:
                    break
                write_atomically(self.pointer, str(version.previous))
                return self.read(version.previous).state
            number = version.previous
        raise NothingToRollBackError("no adopted night lies behind the current state")
