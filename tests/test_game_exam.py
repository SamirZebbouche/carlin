from collections.abc import Callable
from datetime import UTC, datetime

import pytest

from carlin.adapters import Adapters
from carlin.fake_model import FakeModel
from carlin.game_exam import KeptLevels, keep_every, kept_by_game, sit_game_exam
from carlin.games import Game, GameSettings, InProcessSandbox, Sandbox, Sequences, play_games
from carlin.journal import Journal

GAME = Sequences(count=12)
AFTERNOON = datetime(2026, 12, 19, 15, 0, tzinfo=UTC)


def test_every_fourth_level_is_kept_at_first() -> None:
    assert keep_every(GAME) == KeptLevels(GAME, (4, 8, 12))
    assert kept_by_game((keep_every(GAME),)) == {"suites": (4, 8, 12)}


def test_the_score_is_the_share_of_kept_levels_passed() -> None:
    exam = (KeptLevels(GAME, (1, 2, 3, 6)),)  # the fake model is fooled by doubling: levels 3 and 6
    assert sit_game_exam(exam, InProcessSandbox(), FakeModel(), Adapters()) == pytest.approx(0.5)


def test_the_score_depends_on_the_adapters_carlin_is_carried_by() -> None:
    exam = (keep_every(GAME),)
    forgetful = Adapters(1, ("forget games",))
    assert sit_game_exam(exam, InProcessSandbox(), FakeModel(), forgetful) == 0.0


def test_a_game_exam_keeps_at_least_one_level() -> None:
    with pytest.raises(ValueError, match="at least one level"):
        sit_game_exam((), InProcessSandbox(), FakeModel(), Adapters())


class Recording(Sandbox):
    def __init__(self) -> None:
        self.attempts: list[tuple[str, int]] = []

    def attempt(self, game: Game, level: int, player: Callable[[str], str]) -> bool:
        self.attempts.append((game.name, level))
        return game.passes(level, player(game.puzzle(level)))


def test_each_kept_level_is_played_in_the_sandbox() -> None:
    sandbox = Recording()
    sit_game_exam((keep_every(GAME),), sandbox, FakeModel(), Adapters())
    assert sandbox.attempts == [("suites", 4), ("suites", 8), ("suites", 12)]


def test_the_day_never_offers_a_level_kept_for_the_exam() -> None:
    sandbox = Recording()
    every = GameSettings(levels_per_day=len(GAME.levels))
    play_games((GAME,), sandbox, FakeModel(), Adapters(), Journal(), AFTERNOON, every, {"suites": (4, 8, 12)})
    assert [level for _, level in sandbox.attempts] == [1, 2, 3, 5, 6, 7, 9, 10, 11]
