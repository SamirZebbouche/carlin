import pytest
from clocks import SteppingClock

from carlin.day import Day, live_a_day
from carlin.fake_model import FakeModel
from carlin.journal import Journal, Label


def a_day(capacity: int = 3) -> Day:
    return Day(model=FakeModel(), clock=SteppingClock(), journal=Journal(), context_capacity=capacity)


def test_should_answer_what_carlin_heard() -> None:
    assert a_day().hear("good morning") == "I heard: good morning"


def test_should_keep_the_exchange_in_working_memory_until_the_context_fills_up() -> None:
    day = a_day(capacity=3)
    day.hear("one")
    day.hear("two")
    assert [exchange.heard for exchange in day.context] == ["one", "two"]
    assert day.journal.memories == ()


def test_should_compact_the_context_into_the_journal_when_it_fills_up() -> None:
    day = a_day(capacity=2)
    day.hear("one")
    day.hear("two")
    assert day.context == []
    assert [memory.content for memory in day.journal.memories] == ["one", "two"]


def test_should_compact_what_is_left_before_the_night() -> None:
    journal = live_a_day(a_day(capacity=2), ["one", "two", "three"])
    assert [memory.content for memory in journal.memories] == ["one", "two", "three"]


def test_should_label_each_memory_and_give_it_a_salience() -> None:
    journal = live_a_day(a_day(), ["No, that is wrong", "Wow, a comet!", "I disagree with you", "fine"])
    assert [memory.label for memory in journal.memories] == [
        Label.CORRECTION,
        Label.SURPRISE,
        Label.DISAGREEMENT,
        Label.TONE,
    ]
    assert all(0.0 < memory.salience <= 1.0 for memory in journal.memories)


def test_should_date_memories_when_they_enter_the_journal() -> None:
    clock = SteppingClock()
    day = Day(model=FakeModel(), clock=clock, journal=Journal(), context_capacity=1)
    day.hear("one")
    (memory,) = day.journal.memories
    assert memory.lived_at == memory.came_back_at < clock.now()


def test_should_refuse_a_context_that_holds_nothing() -> None:
    with pytest.raises(ValueError, match="context"):
        a_day(capacity=0)


def test_should_give_each_exchange_its_own_identifier_and_keep_the_days_exchanges_for_the_mentor() -> None:
    day = a_day(capacity=2)
    for heard in ("one", "two", "three"):
        day.hear(heard)
    assert [exchange.heard for exchange in day.exchanges] == ["one", "two", "three"]
    identifiers = [exchange.identifier for exchange in day.exchanges]
    assert len(set(identifiers)) == 3
    assert identifiers[0] == f"{day.exchanges[0].at.isoformat()}#1"
