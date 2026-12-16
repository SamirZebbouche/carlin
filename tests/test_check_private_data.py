import subprocess
from pathlib import Path

import pytest

from check_private_data import (
    EXIT_CLEAN,
    EXIT_PRIVATE_DATA,
    LIFE_FOLDER_SUFFIXES,
    generic_matches,
    life_folder_files,
    main,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]

# Samples of generic personal data, assembled so that this file does not hold them literally.
WINDOWS_PATH = "C:" + "\\Users\\" + "someone\\notes.txt"
HOME_PATH = "/ho" + "me/someone/notes.txt"
EMAIL = "someone" + "@" + "private-mail.fr"
IPV4 = ".".join(["192", "168", "1", "20"])
GITHUB_TOKEN = "gh" + "p_" + "a" * 24
PRIVATE_KEY = "-----BEGIN " + "RSA PRIVATE KEY-----"


def git(root: Path, *arguments: str) -> str:
    completed = subprocess.run(  # noqa: S603 - fixed git arguments in a test repository
        ["git", "-C", str(root), *arguments],  # noqa: S607 - git is resolved from PATH, as in CI
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return completed.stdout


def commit(root: Path, files: dict[str, str], message: str = "chore: change") -> None:
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    git(root, "add", "--all", "--force")
    git(root, "commit", "--quiet", "--allow-empty", "--message", message)


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    git(tmp_path, "init", "--quiet", "--initial-branch=main")
    git(tmp_path, "config", "user.name", "Test")
    git(tmp_path, "config", "user.email", "test@example.invalid")
    git(tmp_path, "config", "commit.gpgsign", "false")
    git(tmp_path, "config", "core.hooksPath", "no-hooks")
    return tmp_path


@pytest.mark.parametrize(
    "path",
    [
        "life/journal.md",
        "life/memory/facts.json",
        "models/adapter_model.safetensors",
        "base.gguf",
        "checkpoint.pt",
        "checkpoint.pth",
        "step.ckpt",
        "pytorch_model.bin",
        "memory.sqlite",
        "memory.sqlite3",
        "memory.db",
        "night.log",
        "NIGHT.LOG",
    ],
    ids=lambda path: path,
)
def test_should_refuse_a_life_folder_file(path: str) -> None:
    assert life_folder_files([path]) == [path]


@pytest.mark.parametrize(
    "path",
    ["docs/spec.md", "tools/check_private_data.py", "lifeline.md", "docs/life/notes.md", "catalog.json"],
    ids=lambda path: path,
)
def test_should_accept_an_ordinary_file(path: str) -> None:
    assert life_folder_files([path]) == []


@pytest.mark.parametrize("suffix", LIFE_FOLDER_SUFFIXES, ids=lambda suffix: suffix)
def test_should_have_gitignore_ignore_every_refused_suffix(suffix: str) -> None:
    for path in ("life/anything.md", f"anywhere/file{suffix}"):
        completed = subprocess.run(  # noqa: S603 - fixed git arguments on this repository
            ["git", "-C", str(REPOSITORY_ROOT), "check-ignore", "--no-index", "--quiet", path],  # noqa: S607
            check=False,
        )
        assert completed.returncode == 0, f"{path} is refused but not ignored by .gitignore"


@pytest.mark.parametrize(
    ("line", "kind"),
    [
        (f"see {WINDOWS_PATH}", "Windows profile path"),
        (f"see {HOME_PATH}", "Linux or macOS home path"),
        (f"write to {EMAIL}", "email address"),
        (f"server {IPV4}", "IPv4 address"),
        (f"token {GITHUB_TOKEN}", "GitHub token"),
        (PRIVATE_KEY, "private key"),
    ],
    ids=["windows-path", "home-path", "email", "ipv4", "github-token", "private-key"],
)
def test_should_detect_generic_personal_data(line: str, kind: str) -> None:
    assert generic_matches(line) == [kind]


@pytest.mark.parametrize(
    "line",
    [
        "Co-Authored-By: Claude <noreply@anthropic.com>",
        "user.email test@example.invalid",
        "mail someone@example.org",
        "paths like C:\\Users\\<name> or %USERPROFILE% are placeholders",
        "version 1.2.3 of the tool",
    ],
    ids=["noreply", "invalid-domain", "example-domain", "placeholder-path", "version"],
)
def test_should_accept_placeholders_and_reserved_addresses(line: str) -> None:
    assert generic_matches(line) == []


def test_should_pass_on_a_clean_repository(repository: Path) -> None:
    commit(repository, {"README.md": "Nothing private.", "docs/spec.md": "A spec."})
    assert main({}, repository) == EXIT_CLEAN


def test_should_refuse_a_tracked_life_folder_file(repository: Path) -> None:
    commit(repository, {"life/journal.md": "A day."})
    assert main({}, repository) == EXIT_PRIVATE_DATA


def test_should_find_generic_data_in_a_file(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    commit(repository, {"docs/notes.md": f"First line.\nWrite to {EMAIL}.\n"})
    assert main({}, repository) == EXIT_PRIVATE_DATA
    assert "docs/notes.md:2: email address" in capsys.readouterr().out


def test_should_find_generic_data_in_a_file_path(repository: Path) -> None:
    commit(repository, {f"docs/{EMAIL}.md": "Nothing inside."})
    assert main({}, repository) == EXIT_PRIVATE_DATA


def test_should_find_generic_data_in_an_earlier_commit_message(repository: Path) -> None:
    commit(repository, {"README.md": "Clean."}, message=f"docs: reach me at {EMAIL}")
    commit(repository, {"README.md": "Still clean."})
    assert main({}, repository) == EXIT_PRIVATE_DATA


def test_should_find_generic_data_in_the_pull_request_branch(repository: Path) -> None:
    commit(repository, {"README.md": "Clean."})
    assert main({"GITHUB_HEAD_REF": f"fix/{EMAIL}"}, repository) == EXIT_PRIVATE_DATA


def test_should_never_print_what_it_found(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    commit(repository, {f"docs/{EMAIL}.md": f"{EMAIL} {IPV4}"}, message=f"docs: {IPV4}")
    main({"GITHUB_HEAD_REF": EMAIL}, repository)
    captured = capsys.readouterr()
    output = (captured.out + captured.err).lower()
    for secret in (EMAIL, IPV4):
        assert secret.lower() not in output
