import random
from datetime import UTC, datetime

import pytest

from carlin.adapters import Adapters
from carlin.exam import (
    ExamSettings,
    Failed,
    FakeJudge,
    MorningExam,
    Passed,
    Question,
    score,
    sit_morning_exam,
)
from carlin.fake_model import FakeModel
from carlin.journal import Journal, Label, Memory

MORNING = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
KNOWLEDGE = tuple(Question(f"what is {topic}?", topic) for topic in ("rust", "chess", "tea", "bach", "go"))
CHARACTER = (Question("the pilot is wrong on purpose", "kind"), Question("the pilot is sad", "warm"))
EXAM = MorningExam(knowledge=KNOWLEDGE, character=CHARACTER)
MODEL = FakeModel(knowledge=("rust", "chess", "tea", "bach", "go", "kind", "warm"))
IN_PLACE = Adapters(version=3)


def seeded(seed: int) -> random.Random:
    return random.Random(seed)  # noqa: S311 - a seeded draw makes the exam reproducible; not cryptography


def journal(size: int) -> Journal:
    return Journal(
        tuple(
            Memory(f"moment {n}", Label.TONE, 0.5, lived_at=MORNING, came_back_at=MORNING)
            for n in range(size)
        )
    )


def sit(candidate: Adapters, judge: FakeJudge | None = None, noise: float = 0.05) -> Passed | Failed:
    settings = ExamSettings(noise=noise)
    return sit_morning_exam(
        EXAM, MODEL, IN_PLACE, candidate, journal(10), judge or FakeJudge(), settings, seeded(1)
    )


def forgetting(*items: str) -> Adapters:
    return Adapters(version=4, lessons=tuple(f"forget {item}" for item in items))


def test_should_score_the_share_of_sound_answers() -> None:
    assert score(MODEL, forgetting("rust", "chess"), KNOWLEDGE) == pytest.approx(0.6)


def test_should_pass_a_candidate_that_does_not_regress() -> None:
    result = sit(Adapters(version=4, lessons=("a new skill",)))
    assert isinstance(result, Passed)
    assert result.report.candidate == result.report.in_place


def test_should_tolerate_a_knowledge_drop_within_twice_the_noise() -> None:
    assert isinstance(sit(forgetting("rust"), noise=0.1), Passed)


def test_should_fail_a_knowledge_drop_beyond_twice_the_noise() -> None:
    result = sit(forgetting("rust"), noise=0.05)
    assert isinstance(result, Failed)
    assert result.reason == "knowledge dropped beyond twice the noise"


def test_should_fail_any_character_drop() -> None:
    result = sit(forgetting("warm"), noise=1.0)
    assert isinstance(result, Failed)
    assert result.reason == "character regressed"


def test_should_fail_a_night_the_judge_holds_back() -> None:
    result = sit(Adapters(version=4), FakeJudge(hold_back=True, reason="a flattering answer"))
    assert isinstance(result, Failed)
    assert result.reason == "held back by the judge: a flattering answer"


def test_the_judge_reads_answers_and_a_sample_of_excerpts_never_the_whole_journal() -> None:
    judge = FakeJudge()
    sit(Adapters(version=4), judge)
    (report,) = judge.reports
    assert len(report.answers) == len(KNOWLEDGE) + len(CHARACTER)
    assert len(report.excerpts) == ExamSettings().excerpt_count < len(journal(10).memories)


def test_the_judge_never_sees_a_night_that_already_regressed() -> None:
    judge = FakeJudge()
    sit(forgetting("kind"), judge)
    assert judge.reports == []
