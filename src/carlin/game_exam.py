"""The game exam: levels of Carlin's games kept for the morning exam (spec section 8).

The frame alone holds the kept levels, and the day never offers them. In the morning, each kept level is put,
in the sandbox, to the version in place and to the candidate; only the share of levels each one passed comes
out. Nothing of the run is written anywhere: ``sit_game_exam`` returns a number and keeps nothing else. The
exam is deterministic, scored by the games' own rules without any model; it completes the mentor's exam and
never replaces it.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from carlin.adapters import Adapters
from carlin.games import Game, Sandbox
from carlin.model import Model

KEEP_EVERY = 4  # at first, every fourth level of a game is kept for the exam


@dataclass(frozen=True)
class KeptLevels:
    game: Game
    levels: tuple[int, ...]


type GameExam = tuple[KeptLevels, ...]


def keep_every(game: Game, every: int = KEEP_EVERY) -> KeptLevels:
    """Every ``every``-th level of ``game``, kept for the exam."""
    return KeptLevels(game, tuple(level for level in game.levels if level % every == 0))


def kept_by_game(exam: GameExam) -> Mapping[str, Sequence[int]]:
    """The levels the day must never offer, by game."""
    return {kept.game.name: kept.levels for kept in exam}


@dataclass(frozen=True)
class GameScores:
    in_place: float
    candidate: float


def sit_game_exam(exam: GameExam, sandbox: Sandbox, model: Model, adapters: Adapters) -> float:
    """The share of kept levels Carlin, carried by ``adapters``, passes in the sandbox; nothing else
    leaves."""
    levels = [(kept.game, level) for kept in exam for level in kept.levels]
    if not levels:
        raise ValueError("a game exam keeps at least one level")
    passed = sum(
        sandbox.attempt(game, level, lambda puzzle: model.play(adapters, puzzle)) for game, level in levels
    )
    return passed / len(levels)
