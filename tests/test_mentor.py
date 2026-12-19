import json
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from carlin.agreements import Agreements
from carlin.fake_mentor import FakeMentor
from carlin.journal import Journal, Label, Memory
from carlin.life_folder import LifeFolder, open_life_folder
from carlin.mentor import Contradiction, Lesson, Mentor, Reading, hear_the_mentor, lessons_in
from carlin.model import Exchange

EVENING = datetime(2026, 12, 19, 21, 0, tzinfo=UTC)
OUTSIDE = "mentor.example"


def exchange(heard: str, number: int) -> Exchange:
    at = EVENING - timedelta(hours=1) + timedelta(minutes=number)
    return Exchange(heard=heard, said=f"I heard: {heard}", at=at, identifier=f"{at.isoformat()}#{number}")


DAY = (
    exchange("Book the room for Tuesday", 1),
    exchange("No, I meant Thursday, not Tuesday", 2),
    exchange("My sister lives in the next town", 3),
)


class Scripted(Mentor):
    """Returns the reading it is given, and records what it was handed."""

    def __init__(self, reading: Reading, destination: str | None = None) -> None:
        self.reading = reading
        self._destination = destination
        self.handed: list[tuple[tuple[Exchange, ...], tuple[Lesson, ...]]] = []

    @property
    def destination(self) -> str | None:
        return self._destination

    def read(self, exchanges: Sequence[Exchange], lessons: Sequence[Lesson]) -> Reading:
        self.handed.append((tuple(exchanges), tuple(lessons)))
        return self.reading


@pytest.fixture
def folder(tmp_path: Path) -> LifeFolder:
    return open_life_folder(tmp_path / "life")


def hear(mentor: Mentor, folder: LifeFolder, journal: Journal | None = None) -> Journal:
    return hear_the_mentor(mentor, Agreements(folder), DAY, journal or Journal(), EVENING, folder)


def logged(folder: LifeFolder) -> list[dict[str, object]]:
    path = folder.logs / "mentor.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_should_file_each_lesson_in_the_journal_under_the_label_of_a_lesson(folder: LifeFolder) -> None:
    lesson = Lesson("the pilot meant Thursday all along", explains=DAY[1].identifier)
    journal = hear(Scripted(Reading(lessons=(lesson,))), folder)
    (memory,) = journal.memories
    assert memory.label is Label.LESSON
    assert memory.content == lesson.content
    assert memory.explains == DAY[1].identifier
    assert memory.lived_at == memory.came_back_at == EVENING
    assert lessons_in(journal) == [lesson]


def test_should_hand_the_mentor_the_days_exchanges_and_the_lessons_in_memory(folder: LifeFolder) -> None:
    earlier = Lesson("the pilot plans ahead", explains="an exchange of last week")
    mentor = Scripted(Reading())
    hear(mentor, folder, Journal().add([memory_of(earlier)]))
    assert mentor.handed == [(DAY, (earlier,))]


def test_should_refuse_a_lesson_that_points_to_no_exchange_the_mentor_read(folder: LifeFolder) -> None:
    stray = Lesson("the pilot hates mornings", explains="an exchange that never happened")
    tied = Lesson("the pilot meant Thursday", explains=DAY[1].identifier)
    journal = hear(Scripted(Reading(lessons=(stray, tied))), folder)
    assert lessons_in(journal) == [tied]
    assert logged(folder)[-1]["refused"] == 1


def memory_of(lesson: Lesson) -> Memory:
    at = EVENING - timedelta(days=3)
    return Memory(
        lesson.content,
        Label.LESSON,
        0.5,
        lived_at=at,
        came_back_at=at,
        explains=lesson.explains,
        about_pilot=lesson.about_pilot,
    )


def test_should_drop_a_lesson_the_days_exchanges_contradict(folder: LifeFolder) -> None:
    wrong = Lesson("the pilot wants Tuesdays", explains="an exchange of last week")
    kept = Lesson("the pilot plans ahead", explains="another exchange of last week")
    journal = Journal().add([memory_of(wrong), memory_of(kept)])
    reading = Reading(contradicted=(Contradiction(wrong, by=DAY[1].identifier),))
    after = hear(Scripted(reading), folder, journal)
    assert lessons_in(after) == [kept]
    assert logged(folder)[-1]["dropped"] == 1


def test_should_keep_a_lesson_contradicted_by_no_exchange_the_mentor_read(folder: LifeFolder) -> None:
    lesson = Lesson("the pilot wants Tuesdays", explains="an exchange of last week")
    journal = Journal().add([memory_of(lesson)])
    reading = Reading(contradicted=(Contradiction(lesson, by="an exchange that never happened"),))
    assert lessons_in(hear(Scripted(reading), folder, journal)) == [lesson]


def test_should_mark_a_lesson_that_states_a_fact_about_the_pilot(folder: LifeFolder) -> None:
    fact = Lesson("the pilot has a sister nearby", explains=DAY[2].identifier, about_pilot=True)
    (memory,) = hear(Scripted(Reading(lessons=(fact,))), folder).memories
    assert memory.about_pilot


def test_a_mentor_outside_the_machine_receives_nothing_without_an_agreement(folder: LifeFolder) -> None:
    mentor = Scripted(Reading(lessons=(Lesson("a lesson", explains=DAY[0].identifier),)), destination=OUTSIDE)
    journal = hear(mentor, folder)
    assert mentor.handed == []
    assert journal == Journal()
    assert logged(folder) == [
        {"at": EVENING.isoformat(), "destination": OUTSIDE, "sent": False, "reason": "no agreement"}
    ]


def test_a_mentor_outside_the_machine_reads_once_the_pilot_agreed(folder: LifeFolder) -> None:
    folder.agreements.write_text(f"# the pilot's agreements\n\n{OUTSIDE}\n", encoding="utf-8")
    mentor = Scripted(Reading(), destination=OUTSIDE)
    hear(mentor, folder)
    assert mentor.handed == [(DAY, ())]
    assert logged(folder)[-1]["sent"] is True


def test_a_revoked_agreement_stops_the_next_send_at_once(folder: LifeFolder) -> None:
    folder.agreements.write_text(f"{OUTSIDE}\n", encoding="utf-8")
    mentor = Scripted(Reading(), destination=OUTSIDE)
    hear(mentor, folder)
    folder.agreements.write_text("", encoding="utf-8")
    hear(mentor, folder)
    assert len(mentor.handed) == 1


def test_an_agreement_covers_only_its_own_destination(folder: LifeFolder) -> None:
    folder.agreements.write_text("another.example\n", encoding="utf-8")
    mentor = Scripted(Reading(), destination=OUTSIDE)
    hear(mentor, folder)
    assert mentor.handed == []


def test_a_mentor_on_the_pilots_machine_needs_no_agreement(folder: LifeFolder) -> None:
    mentor = Scripted(Reading())
    hear(mentor, folder)
    assert mentor.handed == [(DAY, ())]


def test_a_day_without_exchanges_sends_nothing(folder: LifeFolder) -> None:
    mentor = Scripted(Reading())
    hear_the_mentor(mentor, Agreements(folder), (), Journal(), EVENING, folder)
    assert mentor.handed == []


def test_the_fake_mentor_explains_corrections_and_notes_facts_about_the_pilot() -> None:
    reading = FakeMentor().read(DAY, ())
    assert reading.lessons == (
        Lesson("the pilot meant to correct: No, I meant Thursday, not Tuesday", explains=DAY[1].identifier),
        Lesson(
            "about the pilot: My sister lives in the next town", explains=DAY[2].identifier, about_pilot=True
        ),
    )
    assert reading.contradicted == ()


def test_the_fake_mentor_drops_a_lesson_the_pilot_takes_back() -> None:
    earlier = Lesson("the pilot meant to correct: No, I meant Thursday, not Tuesday", explains="last week")
    taking_back = exchange("I take back: I meant Thursday", 4)
    reading = FakeMentor().read((taking_back,), (earlier,))
    assert reading.contradicted == (Contradiction(earlier, by=taking_back.identifier),)
