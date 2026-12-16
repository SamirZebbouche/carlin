import io
import subprocess
from pathlib import Path

import pytest
from check_private_data import (
    DENYLIST_VARIABLE,
    EXIT_CLEAN,
    EXIT_PRIVATE_DATA,
    EXIT_USAGE,
    LIFE_FOLDER_SUFFIXES,
    NO_COMMIT,
    compile_denylist,
    generic_matches,
    life_folder_files,
    main,
    parse_denylist,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
WORD = "Zorglub"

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


def write(root: Path, files: dict[str, str]) -> None:
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def commit(root: Path, files: dict[str, str], message: str = "chore: change") -> str:
    write(root, files)
    git(root, "add", "--all", "--force")
    git(root, "commit", "--quiet", "--allow-empty", "--message", message)
    return git(root, "rev-parse", "HEAD").strip()


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    root.mkdir()
    git(root, "init", "--quiet", "--initial-branch=main")
    git(root, "config", "user.name", "Test")
    git(root, "config", "user.email", "test@example.invalid")
    git(root, "config", "commit.gpgsign", "false")
    return root


@pytest.fixture
def environ(tmp_path: Path) -> dict[str, str]:
    denylist = tmp_path / "words.txt"
    denylist.write_text(f"# the pilot's words\n\n{WORD}\n", encoding="utf-8")
    return {DENYLIST_VARIABLE: str(denylist)}


def run(mode: str, root: Path, environ: dict[str, str], stdin: str = "") -> int:
    return main([mode], environ, root, io.StringIO(stdin))


# --- rules ---------------------------------------------------------------------------------------------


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


def test_should_skip_blank_lines_and_comments_in_the_denylist() -> None:
    assert parse_denylist(f"\n  {WORD}  \n# a comment\n\nAcme Corp\n") == (WORD, "Acme Corp")


def test_should_match_a_denylist_word_whatever_its_case() -> None:
    assert compile_denylist([WORD]).search(f"written by {WORD.upper()} yesterday")


def test_should_not_match_a_denylist_word_inside_a_longer_word() -> None:
    assert compile_denylist(["Ann"]).search("Annual report, planned by Joanna") is None


# --- ci mode -------------------------------------------------------------------------------------------


def test_ci_should_pass_on_a_clean_repository(repository: Path) -> None:
    commit(repository, {"README.md": "Nothing private.", "docs/spec.md": "A spec."})
    assert run("ci", repository, {}) == EXIT_CLEAN


def test_ci_should_not_need_the_denylist(repository: Path) -> None:
    commit(repository, {"README.md": f"{WORD} is only in the pilot's denylist."})
    assert run("ci", repository, {}) == EXIT_CLEAN


def test_ci_should_refuse_a_tracked_life_folder_file(repository: Path) -> None:
    commit(repository, {"life/journal.md": "A day."})
    assert run("ci", repository, {}) == EXIT_PRIVATE_DATA


def test_ci_should_find_generic_data_in_a_file(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    commit(repository, {"docs/notes.md": f"First line.\nWrite to {EMAIL}.\n"})
    assert run("ci", repository, {}) == EXIT_PRIVATE_DATA
    assert "docs/notes.md:2: email address" in capsys.readouterr().out


def test_ci_should_find_generic_data_in_a_commit_message(repository: Path) -> None:
    commit(repository, {"README.md": "Clean."}, message=f"docs: reach me at {EMAIL}")
    assert run("ci", repository, {}) == EXIT_PRIVATE_DATA


def test_ci_should_find_generic_data_in_the_pull_request_branch(repository: Path) -> None:
    commit(repository, {"README.md": "Clean."})
    assert run("ci", repository, {"GITHUB_HEAD_REF": f"fix/{EMAIL}"}) == EXIT_PRIVATE_DATA


# --- hooks ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("mode", ["pre-commit", "pre-push"])
def test_hook_should_refuse_when_the_denylist_is_missing(repository: Path, tmp_path: Path, mode: str) -> None:
    commit(repository, {"README.md": "Clean."})
    assert run(mode, repository, {DENYLIST_VARIABLE: str(tmp_path / "absent.txt")}) == EXIT_USAGE


def test_hook_should_refuse_when_the_denylist_holds_no_word(repository: Path, tmp_path: Path) -> None:
    empty = tmp_path / "empty.txt"
    empty.write_text("# nothing yet\n\n", encoding="utf-8")
    assert run("pre-commit", repository, {DENYLIST_VARIABLE: str(empty)}) == EXIT_USAGE


def test_hook_should_find_the_denylist_next_to_the_repository(repository: Path) -> None:
    (repository.parent / "DENYLIST.txt").write_text(f"{WORD}\n", encoding="utf-8")
    write(repository, {"notes.md": f"Met {WORD}."})
    git(repository, "add", "notes.md")
    assert run("pre-commit", repository, {}) == EXIT_PRIVATE_DATA


def test_pre_commit_should_pass_on_clean_staged_files(repository: Path, environ: dict[str, str]) -> None:
    write(repository, {"notes.md": "Nothing private."})
    git(repository, "add", "notes.md")
    assert run("pre-commit", repository, environ) == EXIT_CLEAN


def test_pre_commit_should_find_a_denylist_word_in_a_staged_file(
    repository: Path, environ: dict[str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    write(repository, {"notes.md": f"First line.\nMet {WORD} today.\n"})
    git(repository, "add", "notes.md")
    assert run("pre-commit", repository, environ) == EXIT_PRIVATE_DATA
    assert "notes.md:2: denylist word" in capsys.readouterr().out


def test_pre_commit_should_ignore_unstaged_changes(repository: Path, environ: dict[str, str]) -> None:
    write(repository, {"notes.md": "Clean."})
    git(repository, "add", "notes.md")
    write(repository, {"notes.md": f"Met {WORD}."})
    assert run("pre-commit", repository, environ) == EXIT_CLEAN


def test_pre_commit_should_refuse_a_staged_life_folder_file(
    repository: Path, environ: dict[str, str]
) -> None:
    write(repository, {"life/memory.md": "A memory."})
    git(repository, "add", "--force", "life/memory.md")
    assert run("pre-commit", repository, environ) == EXIT_PRIVATE_DATA


def push_line(local_sha: str, remote_sha: str = NO_COMMIT, branch: str = "feat/x") -> str:
    return f"refs/heads/{branch} {local_sha} refs/heads/{branch} {remote_sha}\n"


def test_pre_push_should_pass_on_clean_commits(repository: Path, environ: dict[str, str]) -> None:
    head = commit(repository, {"README.md": "Clean."})
    assert run("pre-push", repository, environ, push_line(head)) == EXIT_CLEAN


def test_pre_push_should_find_a_denylist_word_in_a_commit_message(
    repository: Path, environ: dict[str, str]
) -> None:
    head = commit(repository, {"README.md": "Clean."}, message=f"docs: notes for {WORD}")
    assert run("pre-push", repository, environ, push_line(head)) == EXIT_PRIVATE_DATA


def test_pre_push_should_find_a_word_added_then_removed_in_an_earlier_commit(
    repository: Path, environ: dict[str, str]
) -> None:
    base = commit(repository, {"README.md": "Clean."})
    commit(repository, {"notes.md": f"Met {WORD}."})
    head = commit(repository, {"notes.md": "Removed."})
    assert run("pre-push", repository, environ, push_line(head, base)) == EXIT_PRIVATE_DATA


def test_pre_push_should_only_scan_commits_not_yet_on_the_remote(
    repository: Path, environ: dict[str, str]
) -> None:
    base = commit(repository, {"notes.md": f"Met {WORD}."})
    head = commit(repository, {"README.md": "Clean."})
    assert run("pre-push", repository, environ, push_line(head, base)) == EXIT_CLEAN


def test_pre_push_should_find_a_denylist_word_in_the_branch_name(
    repository: Path, environ: dict[str, str]
) -> None:
    head = commit(repository, {"README.md": "Clean."})
    line = push_line(head, branch=f"docs/{WORD.lower()}-notes")
    assert run("pre-push", repository, environ, line) == EXIT_PRIVATE_DATA


def test_pre_push_should_accept_a_branch_deletion(repository: Path, environ: dict[str, str]) -> None:
    head = commit(repository, {"README.md": "Clean."})
    line = f"(delete) {NO_COMMIT} refs/heads/{WORD} {head}\n"
    assert run("pre-push", repository, environ, line) == EXIT_CLEAN


def test_hooks_should_never_print_what_they_found(
    repository: Path, environ: dict[str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    head = commit(repository, {f"docs/{WORD}.md": f"{WORD} {EMAIL}"}, message=f"docs: {WORD}")
    run("pre-push", repository, environ, push_line(head, branch=WORD))
    write(repository, {f"{WORD}.md": f"{WORD} {IPV4}"})
    git(repository, "add", f"{WORD}.md")
    run("pre-commit", repository, environ)
    captured = capsys.readouterr()
    output = (captured.out + captured.err).lower()
    for secret in (WORD, EMAIL, IPV4):
        assert secret.lower() not in output


def test_ci_should_never_print_the_generic_data_it_found(
    repository: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    commit(repository, {f"docs/{EMAIL}.md": EMAIL}, message=f"docs: {IPV4}")
    run("ci", repository, {"GITHUB_HEAD_REF": EMAIL})
    captured = capsys.readouterr()
    output = (captured.out + captured.err).lower()
    for secret in (EMAIL, IPV4):
        assert secret.lower() not in output
