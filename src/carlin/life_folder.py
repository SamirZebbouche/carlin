"""The life folder: everything that is Carlin's own life, outside any repository (spec section 13, F12)."""

from dataclasses import dataclass
from pathlib import Path


class LifeFolderInRepositoryError(Exception):
    """The life folder would sit inside a Git working copy, where it could be committed."""


@dataclass(frozen=True)
class LifeFolder:
    root: Path

    @property
    def journal(self) -> Path:
        return self.root / "memory" / "journal.json"

    @property
    def dream_journal(self) -> Path:
        return self.root / "memory" / "dream-journal.json"

    @property
    def logs(self) -> Path:
        return self.root / "logs"


def enclosing_working_copy(path: Path) -> Path | None:
    """The Git working copy holding ``path``, if any: a ``.git`` folder or file in it or above it."""
    for folder in (path, *path.parents):
        if (folder / ".git").exists():
            return folder
    return None


def open_life_folder(path: Path) -> LifeFolder:
    """Open, creating it if needed, the life folder at ``path``; refuse one inside a Git working copy."""
    root = path.expanduser().resolve()
    if enclosing_working_copy(root) is not None:
        raise LifeFolderInRepositoryError("the life folder must live outside any Git working copy")
    folder = LifeFolder(root)
    folder.journal.parent.mkdir(parents=True, exist_ok=True)
    folder.logs.mkdir(parents=True, exist_ok=True)
    return folder
