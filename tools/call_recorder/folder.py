"""Where call recordings live: in the life folder, never inside a Git working copy (spec F12)."""

from collections.abc import Mapping
from pathlib import Path

LIFE_FOLDER_VARIABLE = "CARLIN_LIFE_FOLDER"
DEFAULT_LIFE_FOLDER = Path("~") / "Carlin" / "life"
CALL_RECORDINGS = Path("recordings") / "calls"


class RecordingsInRepositoryError(Exception):
    """The recordings folder would sit inside a Git working copy, where audio could be committed."""


def enclosing_working_copy(path: Path) -> Path | None:
    """The Git working copy holding ``path``, if any: a ``.git`` folder or file in it or above it."""
    for folder in (path, *path.parents):
        if (folder / ".git").exists():
            return folder
    return None


def recordings_folder(environ: Mapping[str, str], override: Path | None = None) -> Path:
    """The folder call recordings go to: ``override`` if given, else ``recordings/calls`` in the life folder.

    The life folder is ``$CARLIN_LIFE_FOLDER``, or ``~/Carlin/life`` when the variable is unset or empty.
    A folder inside a Git working copy is refused: audio never enters a repository.
    """
    if override is not None:
        folder = override
    else:
        life_folder = Path(environ.get(LIFE_FOLDER_VARIABLE) or DEFAULT_LIFE_FOLDER)
        folder = life_folder / CALL_RECORDINGS
    folder = folder.expanduser().resolve()
    if enclosing_working_copy(folder) is not None:
        raise RecordingsInRepositoryError("call recordings must live outside any Git working copy")
    return folder
