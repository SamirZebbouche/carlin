"""The mentor: a large model outside Carlin that explains what the pilot actually meant (spec section 4).

It reads a day's exchanges, once, when the day ends, and writes lessons. A lesson points to the exchange it
explains, and the frame keeps it only if that exchange is one the mentor read; it goes into the journal under
the label of a lesson. A lesson the day's exchanges contradict is dropped from the journal; earlier versions
still hold it (F7). A lesson stating a fact about the pilot is marked so, and the night never trains on it
(F18). Only the frame holds the mentor: the model and the day never reach it, so Carlin can change neither the
mentor nor a lesson once written (F11, F15). A mentor outside the pilot's machine receives nothing without
the pilot's agreement for its destination.
"""

import json
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from carlin.agreements import Agreements
from carlin.journal import Journal, Label, Memory
from carlin.life_folder import LifeFolder
from carlin.model import Exchange

LESSON_SALIENCE = 0.5  # how much a new lesson marks Carlin: a starting value, to adjust with use


@dataclass(frozen=True)
class Lesson:
    content: str
    explains: str  # the identifier of the exchange it explains
    about_pilot: bool = False


@dataclass(frozen=True)
class Contradiction:
    lesson: Lesson
    by: str  # the identifier of the exchange that contradicts it


@dataclass(frozen=True)
class Reading:
    """What the mentor makes of a day: new lessons, and earlier lessons the day contradicts."""

    lessons: tuple[Lesson, ...] = ()
    contradicted: tuple[Contradiction, ...] = ()


class Mentor(ABC):
    @property
    @abstractmethod
    def destination(self) -> str | None:
        """Where the exchanges go to be read; ``None`` when the mentor runs on the pilot's machine."""

    @abstractmethod
    def read(self, exchanges: Sequence[Exchange], lessons: Sequence[Lesson]) -> Reading:
        """Lessons on the day's ``exchanges``, with the earlier ``lessons`` in mind."""


def lesson_of(memory: Memory) -> Lesson:
    return Lesson(memory.content, explains=memory.explains, about_pilot=memory.about_pilot)


def lessons_in(journal: Journal) -> list[Lesson]:
    return [lesson_of(memory) for memory in journal.memories if memory.label is Label.LESSON]


def log(folder: LifeFolder, record: dict[str, object]) -> None:
    with (folder.logs / "mentor.jsonl").open("a", encoding="utf-8") as logs:
        logs.write(json.dumps(record) + "\n")


def hear_the_mentor(
    mentor: Mentor,
    agreements: Agreements,
    exchanges: Sequence[Exchange],
    journal: Journal,
    now: datetime,
    folder: LifeFolder,
) -> Journal:
    """The journal once the mentor read the day: tied lessons filed, contradicted ones dropped."""
    if not exchanges:
        return journal
    sent = {"at": now.isoformat(), "destination": mentor.destination}
    if not agreements.allow(mentor.destination):
        log(folder, {**sent, "sent": False, "reason": "no agreement"})
        return journal
    reading = mentor.read(exchanges, lessons_in(journal))
    read = {exchange.identifier for exchange in exchanges}
    tied = [lesson for lesson in reading.lessons if lesson.explains in read]
    dropped = {contradiction.lesson for contradiction in reading.contradicted if contradiction.by in read}
    gone = [
        memory for memory in journal.memories if memory.label is Label.LESSON and lesson_of(memory) in dropped
    ]
    filed = (
        Memory(
            lesson.content,
            Label.LESSON,
            LESSON_SALIENCE,
            lived_at=now,
            came_back_at=now,
            explains=lesson.explains,
            about_pilot=lesson.about_pilot,
        )
        for lesson in tied
    )
    log(
        folder,
        {
            **sent,
            "sent": True,
            "lessons": len(tied),
            "refused": len(reading.lessons) - len(tied),
            "dropped": len(gone),
        },
    )
    return journal.without(gone).add(filed)
