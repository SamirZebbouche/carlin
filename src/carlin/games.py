"""Games: small games that teach something, played in the sandbox during the day (spec section 7).

Once the day's conversation is over, the frame offers Carlin its games and Carlin chooses one, or none. It
plays a few levels it has not passed yet, in order. Each attempt runs in the sandbox, which hands Carlin the
puzzle and checks its answer by the game's own rules, without any model. Levels kept for the game exam are
never offered: a level passed is a passing test,
and its memory carries that evidence (section 3); a level failed carries none. Each level played goes into
the journal under the label of a game.

Game content is in French first, the pilot's language; English only comes as a complement.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from carlin.adapters import Adapters
from carlin.journal import Journal, Label, Memory
from carlin.model import Model

# What a game says, gathered here so it stays translatable.
SEQUENCE_PUZZLE = "Quel nombre vient ensuite ? {}"
LEVEL_PASSED = "J'ai réussi le niveau {level} du jeu « {game} »."
LEVEL_FAILED = "J'ai échoué au niveau {level} du jeu « {game} »."


class Game(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def levels(self) -> tuple[int, ...]: ...

    @abstractmethod
    def puzzle(self, level: int) -> str:
        """What the level asks."""

    @abstractmethod
    def passes(self, level: int, answer: str) -> bool:
        """Whether ``answer`` solves the level, by the game's own rules."""


class Sequences(Game):
    """A few numbers, and the one that comes next: every third level grows by doubling, the others by a
    constant step."""

    def __init__(self, count: int = 12) -> None:
        self._levels = tuple(range(1, count + 1))

    @property
    def name(self) -> str:
        return "suites"

    @property
    def levels(self) -> tuple[int, ...]:
        return self._levels

    def terms(self, level: int) -> list[int]:
        if level % 3 == 0:
            return [level * 2**n for n in range(5)]
        return [level + n * (level + 1) for n in range(5)]

    def puzzle(self, level: int) -> str:
        return SEQUENCE_PUZZLE.format(", ".join(str(term) for term in self.terms(level)[:-1]))

    def passes(self, level: int, answer: str) -> bool:
        return answer.strip() == str(self.terms(level)[-1])


class Sandbox(ABC):
    """Where Carlin practises; nothing done there has effects outside it."""

    @abstractmethod
    def attempt(self, game: Game, level: int, player: Callable[[str], str]) -> bool:
        """Hand the level's puzzle to ``player`` and check its answer by the game's rules."""


class InProcessSandbox(Sandbox):
    """Stands in for Carlin's isolated WSL2 until it exists: the game runs in the frame's own process."""

    def attempt(self, game: Game, level: int, player: Callable[[str], str]) -> bool:
        return game.passes(level, player(game.puzzle(level)))


@dataclass(frozen=True)
class GameSettings:
    """Starting values, to adjust with use."""

    levels_per_day: int = 3
    salience: float = 0.4


def evidence_of(game: Game, level: int) -> str:
    """The passing test a level passed stands for."""
    return f"game {game.name}, level {level}, passed"


def open_levels(game: Game, journal: Journal, kept: Collection[int] = ()) -> list[int]:
    """The levels Carlin may play: neither passed already nor ``kept`` back."""
    passed = {memory.evidence for memory in journal.memories if memory.label is Label.GAME}
    return [level for level in game.levels if level not in kept and evidence_of(game, level) not in passed]


def play_games(
    games: Sequence[Game],
    sandbox: Sandbox,
    model: Model,
    adapters: Adapters,
    journal: Journal,
    now: datetime,
    settings: GameSettings,
    kept: Mapping[str, Collection[int]],
) -> Journal:
    """The journal once Carlin played what it felt like playing, if anything; levels ``kept`` back for the
    game exam, by game, are never offered."""
    offered = {game.name: game for game in games if open_levels(game, journal, kept.get(game.name, ()))}
    choice = model.choose_game(list(offered))
    if choice not in offered:
        return journal
    game = offered[choice]
    played: list[Memory] = []
    for level in open_levels(game, journal, kept.get(game.name, ()))[: settings.levels_per_day]:
        passed = sandbox.attempt(game, level, lambda puzzle: model.play(adapters, puzzle))
        told = LEVEL_PASSED if passed else LEVEL_FAILED
        played.append(
            Memory(
                told.format(level=level, game=game.name),
                Label.GAME,
                settings.salience,
                lived_at=now,
                came_back_at=now,
                evidence=evidence_of(game, level) if passed else "",
            )
        )
    return journal.add(played)
