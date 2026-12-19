from datetime import UTC, datetime
from pathlib import Path

import pytest

from carlin.adapters import Adapters
from carlin.journal import Journal, Label, Memory
from carlin.life_folder import open_life_folder
from carlin.versions import Moment, NothingToRollBackError, State, Versions

AT = datetime(2026, 12, 16, 22, 0, tzinfo=UTC)


def state(version: int, *contents: str) -> State:
    memories = tuple(Memory(c, Label.TONE, 0.5, lived_at=AT, came_back_at=AT) for c in contents)
    return State(adapters=Adapters(version, (f"lesson {version}",)), journal=Journal(memories))


@pytest.fixture
def versions(tmp_path: Path) -> Versions:
    return Versions(open_life_folder(tmp_path / "life"))


def test_should_start_from_a_blank_state(versions: Versions) -> None:
    assert versions.current() == State()


def test_should_put_the_adopted_state_in_place(versions: Versions) -> None:
    versions.adopt(state(1, "a day"), Moment.DAY)
    assert versions.current() == state(1, "a day")


def test_should_keep_every_earlier_version_on_disk(versions: Versions) -> None:
    versions.adopt(state(1, "a day"), Moment.DAY)
    versions.adopt(state(2, "a day"), Moment.NIGHT)
    assert versions.read(1).state == state(1, "a day")
    assert sorted(path.name for path in versions.root.glob("*.json")) == ["000001.json", "000002.json"]


def test_should_roll_back_to_the_state_before_the_last_adopted_night(versions: Versions) -> None:
    versions.adopt(state(0, "day one"), Moment.DAY)
    versions.adopt(state(1, "day one"), Moment.NIGHT)
    versions.adopt(state(1, "day one", "a dream told"), Moment.WAKING)
    assert versions.roll_back_last_night() == state(0, "day one")
    assert versions.current() == state(0, "day one")
    assert versions.read(3).state == state(1, "day one", "a dream told")


def test_a_state_adopted_after_a_rollback_follows_the_restored_one(versions: Versions) -> None:
    versions.adopt(state(0, "day one"), Moment.DAY)
    versions.adopt(state(1, "day one"), Moment.NIGHT)
    versions.roll_back_last_night()
    number = versions.adopt(state(1, "day one", "day two"), Moment.DAY)
    assert number == 3
    assert versions.read(3).previous == 1


def test_should_refuse_a_rollback_with_no_adopted_night_behind(versions: Versions) -> None:
    versions.adopt(state(0, "day one"), Moment.DAY)
    with pytest.raises(NothingToRollBackError):
        versions.roll_back_last_night()
    assert versions.current() == state(0, "day one")


def test_should_keep_a_lessons_tie_and_its_mark_of_a_fact_about_the_pilot(versions: Versions) -> None:
    lesson = Memory(
        "the pilot has a sister nearby",
        Label.LESSON,
        0.5,
        lived_at=AT,
        came_back_at=AT,
        explains="2026-12-16T21:00:00+00:00#3",
        about_pilot=True,
    )
    versions.adopt(State(journal=Journal((lesson,))), Moment.DAY)
    assert versions.current().journal.memories == (lesson,)


def test_should_keep_the_evidence_behind_a_memory(versions: Versions) -> None:
    level = Memory(
        "J'ai réussi le niveau 1 du jeu « suites ».",
        Label.GAME,
        0.4,
        lived_at=AT,
        came_back_at=AT,
        evidence="game suites, level 1, passed",
    )
    versions.adopt(State(journal=Journal((level,))), Moment.DAY)
    assert versions.current().journal.memories == (level,)
