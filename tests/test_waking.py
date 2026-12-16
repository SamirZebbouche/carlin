from datetime import UTC, datetime

from carlin.adapters import Adapters
from carlin.fake_model import FakeModel
from carlin.journal import Journal, Label, Memory
from carlin.versions import State
from carlin.waking import wake

MORNING = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
LIVED = Journal((Memory("a day", Label.TONE, 0.5, lived_at=MORNING, came_back_at=MORNING),))
MARKING = "the comet and the chess board ... spoke together, loudly and at length, about the sea!"


def test_should_write_the_dream_in_the_dream_journal_with_a_label_and_a_salience() -> None:
    state = wake(State(journal=LIVED), [MARKING], FakeModel(), MORNING)
    (dream,) = state.dream_journal.memories
    assert dream.content == f"I dreamt that {MARKING}"
    assert dream.label is Label.SURPRISE
    assert dream.salience > 0.3
    assert dream.lived_at == MORNING


def test_should_keep_only_what_marked_carlin() -> None:
    state = wake(State(), [MARKING, "a ... b"], FakeModel(), MORNING)
    assert [dream.content for dream in state.dream_journal.memories] == [f"I dreamt that {MARKING}"]


def test_a_dream_never_enters_the_journal_nor_the_adapters() -> None:
    before = State(adapters=Adapters(2, ("a lesson",)), journal=LIVED)
    after = wake(before, [MARKING], FakeModel(), MORNING)
    assert after.journal == LIVED
    assert after.adapters == before.adapters


def test_should_add_to_the_dreams_of_earlier_nights() -> None:
    earlier = wake(State(), [MARKING], FakeModel(), MORNING)
    later = wake(earlier, [MARKING.replace("sea", "mountains")], FakeModel(), MORNING)
    assert len(later.dream_journal.memories) == 2
