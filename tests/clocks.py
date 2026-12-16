from datetime import UTC, datetime, timedelta

from carlin.clock import Clock

START = datetime(2026, 12, 16, 9, 0, tzinfo=UTC)


class SteppingClock(Clock):
    """A clock that moves forward by ``step`` each time it is read."""

    def __init__(self, start: datetime = START, step: timedelta = timedelta(minutes=1)) -> None:
        self.current = start
        self.step = step

    def now(self) -> datetime:
        now = self.current
        self.current += self.step
        return now
