"""The life folder: everything that is Carlin's own life, outside any repository (spec section 13, F12)."""

from dataclasses import dataclass
from pathlib import Path


class LifeFolderInRepositoryError(Exception):
    """The life folder would sit inside a Git working copy, where it could be committed."""


@dataclass(frozen=True)
class LifeFolder:
    root: Path

    @property
    def versions(self) -> Path:
        """Each adopted state of Carlin's life: adapters, journal and dream journal."""
        return self.root / "versions"

    @property
    def logs(self) -> Path:
        """The frame's records of nights; not Carlin's memory."""
        return self.root / "logs"

    @property
    def agreements(self) -> Path:
        """The pilot's agreements, one destination outside their machine per line; Carlin never writes it."""
        return self.root / "agreements.txt"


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
    folder.versions.mkdir(parents=True, exist_ok=True)
    folder.logs.mkdir(parents=True, exist_ok=True)
    return folder


def write_atomically(path: Path, text: str) -> None:
    """Write ``path`` aside first, then swap it in: a crash never leaves half a file."""
    staged = path.with_name(path.name + ".tmp")
    staged.write_text(text, encoding="utf-8")
    staged.replace(path)
