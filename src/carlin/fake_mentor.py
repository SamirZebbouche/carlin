"""A fake mentor: deterministic rules standing in for a large model, so the skeleton runs offline.

It explains every correction, notes what the pilot says about themselves as a fact about the pilot, and
drops an earlier lesson when the pilot says "I take back:" followed by words that lesson holds.
"""

from collections.abc import Sequence

from carlin.fake_model import label_of
from carlin.journal import Label
from carlin.mentor import Contradiction, Lesson, Mentor, Reading
from carlin.model import Exchange

ABOUT_THEMSELVES = ("my ", "i am ", "i'm ")
TAKE_BACK = "i take back:"


class FakeMentor(Mentor):
    def __init__(self, destination: str | None = None) -> None:
        self._destination = destination

    @property
    def destination(self) -> str | None:
        return self._destination

    def read(self, exchanges: Sequence[Exchange], lessons: Sequence[Lesson]) -> Reading:
        written: list[Lesson] = []
        contradicted: list[Contradiction] = []
        for exchange in exchanges:
            heard = exchange.heard.lower()
            if heard.startswith(TAKE_BACK):
                words = heard.removeprefix(TAKE_BACK).strip()
                contradicted.extend(
                    Contradiction(lesson, by=exchange.identifier)
                    for lesson in lessons
                    if words and words in lesson.content.lower()
                )
            elif label_of(exchange.heard) is Label.CORRECTION:
                written.append(Lesson(f"the pilot meant to correct: {exchange.heard}", exchange.identifier))
            elif heard.startswith(ABOUT_THEMSELVES):
                written.append(
                    Lesson(f"about the pilot: {exchange.heard}", exchange.identifier, about_pilot=True)
                )
        return Reading(lessons=tuple(written), contradicted=tuple(contradicted))
