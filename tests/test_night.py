import random
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from carlin.adapters import Adapters
from carlin.fake_model import FakeModel
from carlin.journal import Journal, Label, Memory
from carlin.night import SleepSettings, come_back, faithful_replay, free_activation, sleep

NIGHT = datetime(2026, 12, 16, 23, 0, tzinfo=UTC)
DAY = timedelta(days=1)


def seeded(seed: int) -> random.Random:
    return random.Random(seed)  # noqa: S311 - a seeded draw makes nights reproducible; not cryptography


def memory(content: str, salience: float, age: timedelta = timedelta(hours=1)) -> Memory:
    lived = NIGHT - age
    return Memory(content=content, label=Label.TONE, salience=salience, lived_at=lived, came_back_at=lived)


def test_should_replay_the_most_recent_and_most_salient_moments_first() -> None:
    strong, weak, old = memory("strong", 0.9), memory("weak", 0.2), memory("old", 0.9, age=20 * DAY)
    settings = SleepSettings(replay_count=2, lag_count=0)
    assert faithful_replay(Journal((weak, old, strong)), NIGHT, settings) == [strong, weak]


def test_should_come_back_to_moments_a_few_days_old() -> None:
    today, six_days, month = (
        memory("today", 0.9),
        memory("six days", 0.3, 6 * DAY),
        memory("month", 0.9, 30 * DAY),
    )
    settings = SleepSettings(replay_count=1, lag_count=2)
    assert faithful_replay(Journal((today, six_days, month)), NIGHT, settings) == [today, six_days]


def test_replayed_memories_gain_salience_and_the_others_keep_fading() -> None:
    replayed, left = memory("replayed", 0.5, age=7 * DAY), memory("left", 0.5, age=7 * DAY)
    after = come_back(Journal((replayed, left)), [replayed], NIGHT, boost=0.2)
    assert after.memories[0].salience_at(NIGHT) > replayed.salience_at(NIGHT)
    assert after.memories[1] == left


def test_free_activation_runs_salient_fragments_end_to_end() -> None:
    journal = Journal((memory("first", 0.9), memory("second", 0.8), memory("faint", 0.1)))
    settings = SleepSettings(fragment_count=2, slip_in_chance=0.0)
    traces = free_activation(journal, Journal(), FakeModel(), NIGHT, settings, seeded(1))
    assert traces == ["first ... second"]


def test_free_activation_slips_in_another_fragment_of_carlins_own_memory() -> None:
    journal = Journal((memory("first", 0.9), memory("second", 0.8)))
    dreams = Journal((memory("an old dream", 0.5),))
    settings = SleepSettings(fragment_count=2, slip_in_chance=1.0)
    traces = free_activation(journal, dreams, FakeModel(), NIGHT, settings, seeded(1))
    assert any("an old dream" in trace for trace in traces)


def test_a_night_trains_a_candidate_and_leaves_the_adapters_in_place_untouched() -> None:
    in_place = Adapters(version=4, learnt=("an old skill",))
    journal = Journal((memory("No, that is wrong", 0.9), memory("fine", 0.4)))
    slept = sleep(journal, Journal(), in_place, FakeModel(), NIGHT, SleepSettings(cycles=2), seeded(1))
    assert in_place == Adapters(version=4, learnt=("an old skill",))
    assert slept.candidate.version == 6
    assert slept.candidate.learnt == ("an old skill", "No, that is wrong", "fine")
    assert slept.traces
    assert all(
        m.salience_at(NIGHT) > o.salience_at(NIGHT)
        for m, o in zip(slept.journal.memories, journal.memories, strict=True)
    )


def test_the_same_night_twice_gives_the_same_result() -> None:
    journal = Journal(tuple(memory(f"moment {n}", n / 10) for n in range(1, 10)))
    dreams = Journal((memory("a dream", 0.5),))

    def a_night() -> object:
        return sleep(journal, dreams, Adapters(), FakeModel(), NIGHT, SleepSettings(), seeded(7))

    assert a_night() == a_night()


def test_a_fact_about_the_pilot_is_replayed_but_never_trained_on() -> None:
    fact = replace(memory("the pilot has a sister nearby", 0.9), label=Label.LESSON, about_pilot=True)
    skill = memory("how to book a room", 0.8)
    slept = sleep(
        Journal((fact, skill)), Journal(), Adapters(), FakeModel(), NIGHT, SleepSettings(), seeded(2)
    )
    (replayed_fact,) = (m for m in slept.journal.memories if m.about_pilot)
    assert replayed_fact.came_back_at == NIGHT
    assert slept.candidate.learnt == ("how to book a room",)
