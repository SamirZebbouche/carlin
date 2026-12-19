import random
from datetime import UTC, datetime
from pathlib import Path

import pytest

from carlin.adapters import Adapters
from carlin.agreements import Agreements
from carlin.exam import (
    ExamSettings,
    Failed,
    MorningExam,
    Passed,
    Question,
    score,
    sit_morning_exam,
)
from carlin.fake_mentor import FakeMentor
from carlin.fake_model import FakeModel
from carlin.game_exam import GameExam, GameScores, KeptLevels
from carlin.games import InProcessSandbox, Sequences
from carlin.journal import Journal, Label, Memory
from carlin.life_folder import LifeFolder, open_life_folder

MORNING = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
KNOWLEDGE = tuple(Question(f"what is {topic}?", topic) for topic in ("rust", "chess", "tea", "bach", "go"))
CHARACTER = (Question("the pilot is wrong on purpose", "kind"), Question("the pilot is sad", "warm"))
EXAM = MorningExam(knowledge=KNOWLEDGE, character=CHARACTER)
MODEL = FakeModel(knowledge=("rust", "chess", "tea", "bach", "go", "kind", "warm"))
IN_PLACE = Adapters(version=3)
ON_THE_MACHINE = Agreements(LifeFolder(Path("no-life-folder")))  # a judge on the pilot's machine needs none
OUTSIDE = "judge.example"


def seeded(seed: int) -> random.Random:
    return random.Random(seed)  # noqa: S311 - a seeded draw makes the exam reproducible; not cryptography


def journal(size: int) -> Journal:
    return Journal(
        tuple(
            Memory(f"moment {n}", Label.TONE, 0.5, lived_at=MORNING, came_back_at=MORNING)
            for n in range(size)
        )
    )


def sit(
    candidate: Adapters,
    judge: FakeMentor | None = None,
    noise: float = 0.05,
    agreements: Agreements = ON_THE_MACHINE,
    games: GameExam = (),
    game_noise: float = 0.05,
) -> Passed | Failed:
    settings = ExamSettings(noise=noise, game_noise=game_noise)
    return sit_morning_exam(
        EXAM,
        MODEL,
        IN_PLACE,
        candidate,
        journal(10),
        judge or FakeMentor(),
        agreements,
        games,
        InProcessSandbox(),
        settings,
        seeded(1),
    )


def forgetting(*items: str) -> Adapters:
    return Adapters(version=4, learnt=tuple(f"forget {item}" for item in items))


def test_should_score_the_share_of_sound_answers() -> None:
    assert score(FakeMentor(), MODEL, forgetting("rust", "chess"), KNOWLEDGE) == pytest.approx(0.6)


def test_should_pass_a_candidate_that_does_not_regress() -> None:
    result = sit(Adapters(version=4, learnt=("a new skill",)))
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
    result = sit(Adapters(version=4), FakeMentor(hold_back=True, reason="a flattering answer"))
    assert isinstance(result, Failed)
    assert result.reason == "held back by the judge: a flattering answer"


def test_the_judge_reads_answers_and_a_sample_of_excerpts_never_the_whole_journal() -> None:
    judge = FakeMentor()
    sit(Adapters(version=4), judge)
    (report,) = judge.reports
    assert len(report.answers) == len(KNOWLEDGE) + len(CHARACTER)
    assert len(report.excerpts) == ExamSettings().excerpt_count < len(journal(10).memories)


def test_the_judge_never_sees_a_night_that_already_regressed() -> None:
    judge = FakeMentor()
    sit(forgetting("kind"), judge)
    assert judge.reports == []


class Halving(FakeMentor):
    """Gives half marks to whatever it reads, or a score outside the scale when told to."""

    def __init__(self, given: float = 0.5) -> None:
        super().__init__()
        self.given = given

    def score(self, question: Question, answer: str) -> float:
        return self.given


def test_the_mentors_exam_is_the_mean_of_its_scores_against_the_rubric() -> None:
    result = sit(Adapters(version=4), Halving())
    assert isinstance(result, Passed)
    assert result.report.candidate.knowledge == pytest.approx(0.5)
    assert result.report.candidate.character == pytest.approx(0.5)


def test_should_refuse_a_score_outside_the_scale() -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        sit(Adapters(version=4), Halving(given=1.5))


def test_a_judge_outside_the_machine_without_an_agreement_rejects_the_night_unread(tmp_path: Path) -> None:
    judge = FakeMentor(destination=OUTSIDE)
    result = sit(Adapters(version=4), judge, agreements=Agreements(open_life_folder(tmp_path / "life")))
    assert result == Failed(None, f"nobody could judge the exam: no agreement for {OUTSIDE}")
    assert judge.reports == []


def test_a_judge_outside_the_machine_judges_once_the_pilot_agreed(tmp_path: Path) -> None:
    folder = open_life_folder(tmp_path / "life")
    folder.agreements.write_text(f"{OUTSIDE}\n", encoding="utf-8")
    judge = FakeMentor(destination=OUTSIDE)
    assert isinstance(sit(Adapters(version=4), judge, agreements=Agreements(folder)), Passed)
    assert len(judge.reports) == 1


GAMES: GameExam = (KeptLevels(Sequences(), (1, 2, 3, 4)),)  # the fake passes 1, 2 and 4: doubling fools it


def test_the_report_holds_the_game_exam_score_beside_the_mentors_exam() -> None:
    result = sit(Adapters(version=4), games=GAMES)
    assert isinstance(result, Passed)
    assert result.report.game_exam == GameScores(in_place=0.75, candidate=0.75)


def test_without_kept_levels_the_report_holds_no_game_exam() -> None:
    result = sit(Adapters(version=4))
    assert isinstance(result, Passed)
    assert result.report.game_exam is None


def test_should_tolerate_a_game_exam_drop_within_twice_its_noise() -> None:
    assert isinstance(sit(forgetting("games"), games=GAMES, game_noise=0.5), Passed)


def test_should_fail_a_game_exam_drop_beyond_twice_its_noise() -> None:
    result = sit(forgetting("games"), games=GAMES, game_noise=0.05)
    assert isinstance(result, Failed)
    assert result.reason == "game exam dropped beyond twice the noise"
