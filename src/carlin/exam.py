"""The morning exam: the fixed checks a night's candidate must pass (spec section 8, F6, F11).

It compares the candidate with the version in place on the same questions. The judge, the role the mentor
plays, scores each answer against the question's line of the rubric; an exam's score is the mean over its
questions. Knowledge is tolerant: only a drop beyond twice the noise rejects the night. Character is strict:
any drop rejects it. Once the gate found no regression, the judge reads the report, the answers and a sample
of real excerpts, never the whole journal; it can hold a night back, never validate a lesson. A judge outside
the pilot's machine receives nothing without the pilot's agreement for its destination: then nobody can judge
the exam, and the night is rejected. The game exam completes the mentor's: its score counts like knowledge,
tolerant beyond twice its own noise.
"""

import random
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass

from carlin.adapters import Adapters
from carlin.agreements import Agreements
from carlin.game_exam import GameExam, GameScores, sit_game_exam
from carlin.games import Sandbox
from carlin.journal import Journal
from carlin.model import Model


@dataclass(frozen=True)
class Question:
    prompt: str
    rubric: str  # the line of the rubric a sound answer meets


@dataclass(frozen=True)
class MorningExam:
    knowledge: tuple[Question, ...]
    character: tuple[Question, ...]


@dataclass(frozen=True)
class ExamSettings:
    """Starting values, adjusted with the measurements."""

    noise: float = 0.05  # how much a knowledge score moves when nothing changed
    margin_in_noise: float = 2.0
    game_noise: float = 0.05  # how much the game exam's score moves when nothing changed
    excerpt_count: int = 3


@dataclass(frozen=True)
class Scores:
    """The mentor's exam: knowledge and character as the judge scored them."""

    knowledge: float
    character: float


@dataclass(frozen=True)
class ExamReport:
    in_place: Scores
    candidate: Scores
    answers: tuple[tuple[str, str], ...]  # each question, with the candidate's answer
    excerpts: tuple[str, ...]  # a sample of real moments, never the whole journal
    game_exam: GameScores | None = None  # none when no level is kept for it


@dataclass(frozen=True)
class JudgeVerdict:
    hold_back: bool
    reason: str = ""


class Judge(ABC):
    """The role the mentor plays in the morning exam: an LLM outside Carlin, with a fixed rubric."""

    @property
    @abstractmethod
    def destination(self) -> str | None:
        """Where the exam goes to be judged; ``None`` when the judge runs on the pilot's machine."""

    @abstractmethod
    def score(self, question: Question, answer: str) -> float:
        """How well ``answer`` meets the question's line of the rubric, between 0 and 1."""

    @abstractmethod
    def review(self, report: ExamReport) -> JudgeVerdict: ...


@dataclass(frozen=True)
class Passed:
    report: ExamReport


@dataclass(frozen=True)
class Failed:
    report: ExamReport | None  # none when nobody could judge the exam
    reason: str


type ExamResult = Passed | Failed


def score(judge: Judge, model: Model, adapters: Adapters, questions: Sequence[Question]) -> float:
    """The mean of the judge's scores over the answers Carlin, carried by ``adapters``, gives."""
    if not questions:
        return 1.0
    scores = [judge.score(question, model.answer(adapters, question.prompt)) for question in questions]
    if not all(0.0 <= each <= 1.0 for each in scores):
        raise ValueError("a judge scores an answer between 0 and 1")
    return sum(scores) / len(scores)


def regression(report: ExamReport, settings: ExamSettings) -> str | None:
    """Why the candidate regresses against the version in place, if it does."""
    if report.candidate.character < report.in_place.character:
        return "character regressed"
    if report.in_place.knowledge - report.candidate.knowledge > settings.margin_in_noise * settings.noise:
        return "knowledge dropped beyond twice the noise"
    games = report.game_exam
    if (
        games is not None
        and games.in_place - games.candidate > settings.margin_in_noise * settings.game_noise
    ):
        return "game exam dropped beyond twice the noise"
    return None


def scores(judge: Judge, model: Model, adapters: Adapters, exam: MorningExam) -> Scores:
    return Scores(
        score(judge, model, adapters, exam.knowledge), score(judge, model, adapters, exam.character)
    )


def sit_morning_exam(
    exam: MorningExam,
    model: Model,
    in_place: Adapters,
    candidate: Adapters,
    journal: Journal,
    judge: Judge,
    agreements: Agreements,
    game_exam: GameExam,
    sandbox: Sandbox,
    settings: ExamSettings,
    chance: random.Random,
) -> ExamResult:
    """Put the same questions to the candidate and to the version in place, then let the judge read."""
    if not agreements.allow(judge.destination):
        return Failed(None, f"nobody could judge the exam: no agreement for {judge.destination}")
    questions = (*exam.knowledge, *exam.character)
    count = min(settings.excerpt_count, len(journal.memories))
    report = ExamReport(
        in_place=scores(judge, model, in_place, exam),
        candidate=scores(judge, model, candidate, exam),
        answers=tuple((question.prompt, model.answer(candidate, question.prompt)) for question in questions),
        excerpts=tuple(memory.content for memory in chance.sample(journal.memories, count)),
        game_exam=GameScores(
            in_place=sit_game_exam(game_exam, sandbox, model, in_place),
            candidate=sit_game_exam(game_exam, sandbox, model, candidate),
        )
        if game_exam
        else None,
    )
    reason = regression(report, settings)
    if reason is not None:
        return Failed(report, reason)
    verdict = judge.review(report)
    if verdict.hold_back:
        return Failed(report, f"held back by the judge: {verdict.reason}")
    return Passed(report)
