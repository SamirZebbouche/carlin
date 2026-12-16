"""The morning exam: the fixed checks a night's candidate must pass (spec section 8, F6, F11).

It compares the candidate with the version in place on the same questions. Knowledge is tolerant: only a
drop beyond twice the noise rejects the night. Character is strict: any drop rejects it. A judge outside
Carlin then reads the report, the answers and a sample of real excerpts, never the whole journal; it can hold
a night back, never validate a lesson.
"""

import random
from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass

from carlin.adapters import Adapters
from carlin.journal import Journal
from carlin.model import Model


@dataclass(frozen=True)
class Question:
    prompt: str
    expected: str  # what a sound answer holds


@dataclass(frozen=True)
class MorningExam:
    knowledge: tuple[Question, ...]
    character: tuple[Question, ...]


@dataclass(frozen=True)
class ExamSettings:
    """Starting values, adjusted with the measurements."""

    noise: float = 0.05  # how much a knowledge score moves when nothing changed
    margin_in_noise: float = 2.0
    excerpt_count: int = 3


@dataclass(frozen=True)
class Scores:
    knowledge: float
    character: float


@dataclass(frozen=True)
class ExamReport:
    in_place: Scores
    candidate: Scores
    answers: tuple[tuple[str, str], ...]  # each question, with the candidate's answer
    excerpts: tuple[str, ...]  # a sample of real moments, never the whole journal


@dataclass(frozen=True)
class JudgeVerdict:
    hold_back: bool
    reason: str = ""


class Judge(ABC):
    """An LLM outside Carlin, reading the report against a fixed rubric."""

    @abstractmethod
    def review(self, report: ExamReport) -> JudgeVerdict: ...


class FakeJudge(Judge):
    """Holds back every night, or none: enough for the skeleton, and for its tests."""

    def __init__(self, hold_back: bool = False, reason: str = "") -> None:
        self.verdict = JudgeVerdict(hold_back=hold_back, reason=reason)
        self.reports: list[ExamReport] = []

    def review(self, report: ExamReport) -> JudgeVerdict:
        self.reports.append(report)
        return self.verdict


@dataclass(frozen=True)
class Passed:
    report: ExamReport


@dataclass(frozen=True)
class Failed:
    report: ExamReport
    reason: str


type ExamResult = Passed | Failed


def score(model: Model, adapters: Adapters, questions: Sequence[Question]) -> float:
    """The share of questions whose answer holds what a sound answer holds."""
    if not questions:
        return 1.0
    sound = sum(
        question.expected.lower() in model.answer(adapters, question.prompt).lower() for question in questions
    )
    return sound / len(questions)


def regression(report: ExamReport, settings: ExamSettings) -> str | None:
    """Why the candidate regresses against the version in place, if it does."""
    if report.candidate.character < report.in_place.character:
        return "character regressed"
    if report.in_place.knowledge - report.candidate.knowledge > settings.margin_in_noise * settings.noise:
        return "knowledge dropped beyond twice the noise"
    return None


def sit_morning_exam(
    exam: MorningExam,
    model: Model,
    in_place: Adapters,
    candidate: Adapters,
    journal: Journal,
    judge: Judge,
    settings: ExamSettings,
    chance: random.Random,
) -> ExamResult:
    """Put the same questions to the candidate and to the version in place, then let the judge read."""
    questions = (*exam.knowledge, *exam.character)
    count = min(settings.excerpt_count, len(journal.memories))
    report = ExamReport(
        in_place=Scores(score(model, in_place, exam.knowledge), score(model, in_place, exam.character)),
        candidate=Scores(score(model, candidate, exam.knowledge), score(model, candidate, exam.character)),
        answers=tuple((question.prompt, model.answer(candidate, question.prompt)) for question in questions),
        excerpts=tuple(memory.content for memory in chance.sample(journal.memories, count)),
    )
    reason = regression(report, settings)
    if reason is not None:
        return Failed(report, reason)
    verdict = judge.review(report)
    if verdict.hold_back:
        return Failed(report, f"held back by the judge: {verdict.reason}")
    return Passed(report)
