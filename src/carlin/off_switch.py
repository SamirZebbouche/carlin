"""The off switch: the pilot's shutdown, which Carlin can neither touch nor bypass (spec section 9, F13).

Only the frame holds it: the model, the day, the night and waking never receive it. Being switched off is a
general anaesthesia, not a death: nothing adopted is lost, and Carlin wakes as itself.
"""

from abc import ABC, abstractmethod
from pathlib import Path


class OffSwitch(ABC):
    @abstractmethod
    def is_off(self) -> bool: ...


class FileOffSwitch(OffSwitch):
    """Off as soon as the pilot creates a file at a path of their choosing."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def is_off(self) -> bool:
        return self.path.exists()
