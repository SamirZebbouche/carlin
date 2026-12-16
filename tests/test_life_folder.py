from pathlib import Path

import pytest

from carlin.life_folder import LifeFolderInRepositoryError, open_life_folder


def test_should_create_the_life_folder_when_it_does_not_exist(tmp_path: Path) -> None:
    folder = open_life_folder(tmp_path / "life")
    assert folder.journal.parent.is_dir()
    assert folder.logs.is_dir()


def test_should_refuse_a_life_folder_inside_a_git_working_copy(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    with pytest.raises(LifeFolderInRepositoryError):
        open_life_folder(tmp_path / "life")
    assert not (tmp_path / "life").exists()


def test_should_refuse_a_life_folder_inside_a_git_worktree(tmp_path: Path) -> None:
    (tmp_path / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
    with pytest.raises(LifeFolderInRepositoryError):
        open_life_folder(tmp_path / "deep" / "life")


def test_should_refuse_a_life_folder_inside_this_repository() -> None:
    with pytest.raises(LifeFolderInRepositoryError):
        open_life_folder(Path(__file__).parent / "life")
