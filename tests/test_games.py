from collections.abc import Callable, Sequence
from datetime import UTC, datetime

import pytest

from carlin.adapters import Adapters
from carlin.fake_model import FakeModel
from carlin.games import (
    Game,
    GameSettings,
    InProcessSandbox,
    Sandbox,
    Sequences,
    evidence_of,
    open_levels,
    play_games,
)
from carlin.journal import Journal, Label

AFTERNOON = datetime(2026, 12, 19, 15, 0, tzinfo=UTC)
GAME = Sequences(count=6)


def play(
    journal: Journal = Journal(),  # noqa: B008 - a frozen, empty journal is safe to share
    model: FakeModel | None = None,
    sandbox: Sandbox | None = None,
    adapters: Adapters = Adapters(),  # noqa: B008 - frozen
) -> Journal:
    return play_games(
        (GAME,),
        sandbox or InProcessSandbox(),
        model or FakeModel(),
        adapters,
        journal,
        AFTERNOON,
        GameSettings(levels_per_day=3),
        {},
    )


def test_a_game_of_sequences_asks_in_french_and_scores_by_its_own_rules() -> None:
    assert GAME.puzzle(1) == "Quel nombre vient ensuite ? 1, 3, 5, 7"
    assert GAME.passes(1, " 9 ")
    assert not GAME.passes(1, "8")
    assert GAME.puzzle(3) == "Quel nombre vient ensuite ? 3, 6, 12, 24"
    assert GAME.passes(3, "48")


def test_each_level_played_goes_into_the_journal_under_the_label_of_a_game() -> None:
    journal = play()
    assert [memory.content for memory in journal.memories] == [
        "J'ai réussi le niveau 1 du jeu « suites ».",
        "J'ai réussi le niveau 2 du jeu « suites ».",
        "J'ai échoué au niveau 3 du jeu « suites ».",
    ]
    assert all(memory.label is Label.GAME for memory in journal.memories)
    assert all(memory.lived_at == AFTERNOON for memory in journal.memories)


def test_a_level_passed_carries_its_evidence_and_a_level_failed_none() -> None:
    passed, _, failed = play().memories
    assert passed.evidence == evidence_of(GAME, 1)
    assert failed.evidence == ""


def test_the_next_day_carlin_plays_the_levels_it_has_not_passed_yet() -> None:
    first = play()
    assert open_levels(GAME, first) == [3, 4, 5, 6]
    second = play(first)
    played = [memory.content for memory in second.memories[len(first.memories) :]]
    assert played[0] == "J'ai échoué au niveau 3 du jeu « suites »."


def test_levels_kept_back_are_never_open_to_play() -> None:
    assert open_levels(GAME, Journal(), kept={2, 5}) == [1, 3, 4, 6]


def test_carlin_may_not_feel_like_playing() -> None:
    assert play(model=FakeModel(playful=False)) == Journal()


class Choosy(FakeModel):
    def __init__(self, choice: str | None) -> None:
        super().__init__()
        self.choice = choice
        self.offered: list[str] = []

    def choose_game(self, offered: Sequence[str]) -> str | None:
        self.offered = list(offered)
        return self.choice


def test_carlin_chooses_among_the_games_offered_and_nothing_else() -> None:
    model = Choosy("a game nobody offered")
    assert play(model=model) == Journal()
    assert model.offered == ["suites"]


def test_a_game_with_every_level_passed_is_no_longer_offered() -> None:
    every = GameSettings(levels_per_day=len(GAME.levels))
    done = play_games((GAME,), Always(), FakeModel(), Adapters(), Journal(), AFTERNOON, every, {})
    model = Choosy(None)
    assert play(done, model=model) == done
    assert model.offered == []


class Always(Sandbox):
    """A sandbox where every attempt passes, to reach the end of a game quickly."""

    def attempt(self, game: Game, level: int, player: Callable[[str], str]) -> bool:
        player(game.puzzle(level))
        return True


def test_each_attempt_runs_in_the_sandbox_with_the_adapters_in_place() -> None:
    seen: list[str] = []

    class Watching(Sandbox):
        def attempt(self, game: Game, level: int, player: Callable[[str], str]) -> bool:
            answer = player(game.puzzle(level))
            seen.append(answer)
            return game.passes(level, answer)

    journal = play(sandbox=Watching(), adapters=Adapters(1, ("forget games",)))
    assert seen == ["je ne sais pas"] * 3
    assert all(memory.evidence == "" for memory in journal.memories)


@pytest.mark.parametrize("level", GAME.levels)
def test_every_level_has_a_single_answer_the_game_accepts(level: int) -> None:
    assert GAME.passes(level, str(GAME.terms(level)[-1]))
