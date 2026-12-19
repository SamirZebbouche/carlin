"""The day: Carlin hears the pilot and answers, and its working memory is compacted into the journal.

When the context fills up, it is compacted into the journal (spec section 7); what is left of it is compacted
before the night, so the night replays the whole day.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field

from carlin.clock import Clock
from carlin.journal import Journal
from carlin.model import Exchange, Model


@dataclass
class Day:
    model: Model
    clock: Clock
    journal: Journal
    context_capacity: int = 8
    context: list[Exchange] = field(default_factory=list)
    exchanges: list[Exchange] = field(default_factory=list)  # all of the day's, for the mentor to read

    def __post_init__(self) -> None:
        if self.context_capacity < 1:
            raise ValueError("the context holds at least one exchange")

    def hear(self, heard: str) -> str:
        said = self.model.respond(self.context, heard)
        at = self.clock.now()
        exchange = Exchange(
            heard=heard, said=said, at=at, identifier=f"{at.isoformat()}#{len(self.exchanges) + 1}"
        )
        self.exchanges.append(exchange)
        self.context.append(exchange)
        if len(self.context) >= self.context_capacity:
            self.compact()
        return said

    def compact(self) -> None:
        """Move the working memory into the journal, as memories lived now."""
        if not self.context:
            return
        now = self.clock.now()
        self.journal = self.journal.add(kept.lived_at(now) for kept in self.model.compact(self.context))
        self.context.clear()


def live_a_day(day: Day, heard: Iterable[str]) -> Journal:
    """Live through what the pilot says, then compact what is left before the night."""
    for utterance in heard:
        day.hear(utterance)
    day.compact()
    return day.journal
