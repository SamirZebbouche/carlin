"""Sticky notes: the adapters a night trains on top of the frozen base weights (spec section 8).

Real training is out of the skeleton's scope: here an adapters value only records its version and what it
was trained on, which is enough for the night, the morning exam and the rollback to work on.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Adapters:
    version: int = 0
    lessons: tuple[str, ...] = ()
