from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from carlin.journal import Journal, Label, Memory, load_journal, save_journal

NOON = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)
WEEK = timedelta(days=7)


def memory(content: str = "the pilot laughed", salience: float = 0.8, at: datetime = NOON) -> Memory:
    return Memory(content=content, label=Label.TONE, salience=salience, lived_at=at, came_back_at=at)


def test_should_halve_the_salience_after_one_half_life() -> None:
    assert memory(salience=0.8).salience_at(NOON + WEEK, half_life=WEEK) == pytest.approx(0.4)


def test_should_keep_the_salience_when_no_time_passed() -> None:
    assert memory(salience=0.8).salience_at(NOON) == pytest.approx(0.8)


def test_should_raise_the_faded_salience_when_the_memory_comes_back() -> None:
    back = memory(salience=0.8).come_back(NOON + WEEK, boost=0.3, half_life=WEEK)
    assert back.salience == pytest.approx(0.7)
    assert back.came_back_at == NOON + WEEK
    assert back.lived_at == NOON


def test_should_cap_the_salience_at_one() -> None:
    assert memory(salience=0.9).come_back(NOON, boost=0.5).salience == 1.0


def test_a_memory_that_came_back_fades_slower_than_one_left_alone() -> None:
    left_alone = memory(salience=0.8)
    came_back = left_alone.come_back(NOON + WEEK, boost=0.2, half_life=WEEK)
    later = NOON + 2 * WEEK
    assert came_back.salience_at(later, half_life=WEEK) > left_alone.salience_at(later, half_life=WEEK)


@pytest.mark.parametrize("salience", [-0.1, 1.1], ids=["negative", "above-one"])
def test_should_refuse_a_salience_outside_zero_and_one(salience: float) -> None:
    with pytest.raises(ValueError, match="salience"):
        memory(salience=salience)


def test_should_list_the_most_salient_memories_first() -> None:
    old = memory("old but strong", salience=0.9, at=NOON - 3 * WEEK)
    fresh = memory("fresh", salience=0.5)
    weak = memory("weak", salience=0.1)
    journal = Journal().add([old, fresh, weak])
    assert journal.most_salient(NOON, 2) == [fresh, old]


def test_should_give_back_the_saved_journal(tmp_path: Path) -> None:
    path = tmp_path / "journal.json"
    journal = Journal().add([memory("un souvenir accentué"), memory("a correction", salience=0.2)])
    save_journal(path, journal)
    assert load_journal(path) == journal
    assert not path.with_suffix(".tmp").exists()


def test_should_start_an_empty_journal_when_none_was_saved(tmp_path: Path) -> None:
    assert load_journal(tmp_path / "journal.json") == Journal()
