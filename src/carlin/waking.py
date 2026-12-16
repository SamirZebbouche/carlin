"""Waking: Carlin tells itself what it dreamed, and writes it in its dream journal (spec section 8).

Carlin's "I" looks at the traces free activation left and composes a dream out of them, keeping only what
marked it, with a label and a salience. A dream stays a dream: material and hypotheses, never evidence (F3);
it goes in the dream journal, never in the journal the nights train on.
"""

from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime

from carlin.model import Model
from carlin.versions import State


def wake(state: State, traces: Sequence[str], model: Model, now: datetime) -> State:
    """The state in place, with the dreams Carlin told itself added to its dream journal."""
    dreams = (told.lived_at(now) for told in model.tell_dream(traces))
    return replace(state, dream_journal=state.dream_journal.add(dreams))
