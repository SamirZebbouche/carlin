import io
import json
import subprocess
from pathlib import Path

import pytest

import guardrails
from guardrails import (
    ACK_LABEL,
    EXIT_ALLOWED,
    EXIT_REFUSED,
    NO_COMMIT,
    ci_main,
    is_guarded,
    load_guarded_paths,
    parse_guarded_paths,
    parse_labels,
    pre_push_main,
    session_decision,
    session_main,
)

GUARDED = ("CLAUDE.md", ".claude/", ".github/workflows/", ".githooks/", "LICENSE")
WORD = "zorblax"  # a made-up denylist word: tests never use a real one


def run_git(root: Path, *arguments: str) -> str:
    completed = subprocess.run(  # noqa: S603 - fixed git arguments in a test repository
        ["git", "-C", str(root), *arguments],  # noqa: S607 - git is resolved from PATH, as in CI
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return completed.stdout


def commit(root: Path, path: str, content: str, message: str = "chore: change a file") -> str:
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(content, encoding="utf-8")
    run_git(root, "add", "--all")
    run_git(root, "commit", "--quiet", "-m", message)
    return run_git(root, "rev-parse", "HEAD").strip()


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A clone whose main is already pushed to a bare remote, isolated from the machine's git settings."""
    empty_config = tmp_path / "gitconfig"
    empty_config.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty_config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.delenv("DENYLIST", raising=False)
    remote = tmp_path / "remote.git"
    root = tmp_path / "work"
    run_git(tmp_path, "init", "--quiet", "--bare", str(remote))
    run_git(tmp_path, "init", "--quiet", "-b", "main", str(root))
    run_git(root, "config", "user.name", "Test")
    run_git(root, "config", "user.email", "test@example.com")
    run_git(root, "config", "commit.gpgsign", "false")
    commit(root, "README.md", "Carlin\n", "docs: start")
    run_git(root, "remote", "add", "origin", str(remote))
    run_git(root, "push", "--quiet", "origin", "main")
    return root


@pytest.fixture
def denylist(tmp_path: Path) -> Path:
    path = tmp_path / "denylist.txt"
    path.write_text(f"# one word or phrase per line\n{WORD}\n", encoding="utf-8")
    return path


def configure(root: Path, denylist: Path) -> None:
    run_git(root, "config", "hooks.denylist", str(denylist))


def push(root: Path, branch: str = "feat/topic", environ: dict[str, str] | None = None) -> int:
    sha = run_git(root, "rev-parse", "HEAD").strip()
    updates = io.StringIO(f"refs/heads/topic {sha} refs/heads/{branch} {NO_COMMIT}\n")
    return pre_push_main(["origin", "url"], environ or {}, root, updates)


# --- guarded paths -------------------------------------------------------------------------------------


def test_the_guarded_paths_file_lists_the_guardrails() -> None:
    assert set(load_guarded_paths()) == set(GUARDED)


def test_comments_and_blank_lines_are_not_guarded_paths() -> None:
    assert parse_guarded_paths("# a comment\n\nCLAUDE.md\n  .claude/  \n") == ("CLAUDE.md", ".claude/")


@pytest.mark.parametrize(
    "path",
    ["CLAUDE.md", ".claude/settings.json", ".claude/skills/a/SKILL.md", ".github/workflows/ci.yml",
     ".githooks/pre-push", "LICENSE", ".github\\workflows\\ci.yml"],
)  # fmt: skip
def test_a_guardrail_is_guarded(path: str) -> None:
    assert is_guarded(path, GUARDED)


@pytest.mark.parametrize(
    "path",
    ["README.md", "docs/development.md", "docs/spec.md", ".claudeignore", "LICENSE.txt", "tools/CLAUDE.md"],
)
def test_an_ordinary_file_is_not_guarded(path: str) -> None:
    assert not is_guarded(path, GUARDED)


# --- session guard -------------------------------------------------------------------------------------


def payload(file_path: str, key: str = "file_path") -> str:
    return json.dumps({"tool_name": "Edit", "tool_input": {key: file_path}})


def is_ask(decision: str | None) -> bool:
    return decision is not None and json.loads(decision)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_editing_a_guarded_path_asks_the_pilot(tmp_path: Path) -> None:
    decision = session_decision(payload(str(tmp_path / ".claude" / "settings.json")), str(tmp_path), GUARDED)
    assert is_ask(decision)


def test_editing_an_ordinary_file_goes_through(tmp_path: Path) -> None:
    assert session_decision(payload(str(tmp_path / "tools" / "x.py")), str(tmp_path), GUARDED) is None


def test_a_relative_path_is_read_from_the_project_root(tmp_path: Path) -> None:
    assert is_ask(session_decision(payload("CLAUDE.md"), str(tmp_path), GUARDED))


def test_a_notebook_path_is_guarded_too(tmp_path: Path) -> None:
    decision = session_decision(payload(str(tmp_path / "LICENSE"), "notebook_path"), str(tmp_path), GUARDED)
    assert is_ask(decision)


def test_a_file_outside_the_project_is_not_a_guardrail(tmp_path: Path) -> None:
    project = tmp_path / "project"
    decision = session_decision(payload(str(tmp_path / "elsewhere" / "CLAUDE.md")), str(project), GUARDED)
    assert decision is None


def test_paths_in_a_worktree_are_read_from_the_worktree_root(tmp_path: Path) -> None:
    worktree = tmp_path / ".claude" / "worktrees" / "topic"
    worktree.mkdir(parents=True)
    (worktree / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
    assert is_ask(session_decision(payload(str(worktree / "CLAUDE.md")), str(tmp_path), GUARDED))
    assert session_decision(payload(str(worktree / "tools" / "x.py")), str(tmp_path), GUARDED) is None


def test_the_project_falls_back_on_the_payload_working_directory(tmp_path: Path) -> None:
    text = json.dumps({"cwd": str(tmp_path), "tool_input": {"file_path": str(tmp_path / "CLAUDE.md")}})
    assert is_ask(session_decision(text, "", GUARDED))


@pytest.mark.parametrize("text", ["not json", "[]", '{"tool_input": {}}', '{"tool_input": {"file_path": 3}}'])
def test_an_unreadable_tool_call_asks_the_pilot(tmp_path: Path, text: str) -> None:
    assert is_ask(session_decision(text, str(tmp_path), GUARDED))


def test_the_session_hook_prints_its_decision_and_never_blocks_by_exit_code(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    stdin = io.StringIO(payload(str(tmp_path / "CLAUDE.md")))
    assert session_main(stdin, {"CLAUDE_PROJECT_DIR": str(tmp_path)}) == EXIT_ALLOWED
    assert is_ask(capsys.readouterr().out)


def test_a_failing_session_hook_asks_the_pilot(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(guardrails, "GUARDED_PATHS_FILE", tmp_path / "missing.txt")
    stdin = io.StringIO(payload(str(tmp_path / "README.md")))
    assert session_main(stdin, {"CLAUDE_PROJECT_DIR": str(tmp_path)}) == EXIT_ALLOWED
    assert is_ask(capsys.readouterr().out)


# --- CI guard ------------------------------------------------------------------------------------------


def pull_request(labels: list[str]) -> dict[str, str]:
    return {"GITHUB_EVENT_NAME": "pull_request", "GITHUB_BASE_REF": "main", "PR_LABELS": json.dumps(labels)}


def test_a_pull_request_changing_a_guardrail_fails_without_the_label(repo: Path) -> None:
    run_git(repo, "switch", "--quiet", "-c", "topic")
    commit(repo, "CLAUDE.md", "changed\n")
    assert ci_main(pull_request(["documentation"]), repo, GUARDED) == EXIT_REFUSED


def test_the_pilots_label_acknowledges_a_guardrail_change(repo: Path) -> None:
    run_git(repo, "switch", "--quiet", "-c", "topic")
    commit(repo, ".github/workflows/ci.yml", "changed\n")
    assert ci_main(pull_request([ACK_LABEL]), repo, GUARDED) == EXIT_ALLOWED


def test_a_pull_request_changing_no_guardrail_passes(repo: Path) -> None:
    run_git(repo, "switch", "--quiet", "-c", "topic")
    commit(repo, "tools/x.py", "x = 1\n")
    assert ci_main(pull_request([]), repo, GUARDED) == EXIT_ALLOWED


def test_a_push_to_main_has_no_guardrail_to_acknowledge(repo: Path) -> None:
    assert ci_main({"GITHUB_EVENT_NAME": "push"}, repo, GUARDED) == EXIT_ALLOWED


@pytest.mark.parametrize("text", ["", "null", "not json", '{"a": 1}'])
def test_unreadable_labels_acknowledge_nothing(text: str) -> None:
    assert parse_labels(text) == frozenset()


# --- pre-push guard ------------------------------------------------------------------------------------


def test_a_clean_push_goes_through(repo: Path, denylist: Path) -> None:
    configure(repo, denylist)
    commit(repo, "notes.md", "nothing private here\n")
    assert push(repo) == EXIT_ALLOWED


def test_a_word_in_an_added_line_refuses_the_push_without_printing_it(
    repo: Path, denylist: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    configure(repo, denylist)
    commit(repo, "notes.md", f"first line\nmet {WORD.upper()} today\n")
    assert push(repo) == EXIT_REFUSED
    error = capsys.readouterr().err
    assert "notes.md:2" in error
    assert WORD not in error.lower()


def test_a_word_in_a_file_name_refuses_the_push(
    repo: Path, denylist: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    configure(repo, denylist)
    commit(repo, f"notes/{WORD}.md", "nothing\n")
    assert push(repo) == EXIT_REFUSED
    error = capsys.readouterr().err
    assert "notes/***.md" in error
    assert WORD not in error.lower()


def test_a_word_in_a_commit_message_refuses_the_push(
    repo: Path, denylist: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    configure(repo, denylist)
    commit(repo, "notes.md", "nothing\n", f"docs: write down\n\nas {WORD} said")
    assert push(repo) == EXIT_REFUSED
    error = capsys.readouterr().err
    assert "message, line 3" in error
    assert WORD not in error.lower()


def test_a_word_in_the_branch_name_refuses_the_push(repo: Path, denylist: Path) -> None:
    configure(repo, denylist)
    commit(repo, "notes.md", "nothing\n")
    assert push(repo, branch=f"feat/{WORD}-notes") == EXIT_REFUSED


def test_a_word_only_matches_whole(repo: Path, denylist: Path) -> None:
    configure(repo, denylist)
    commit(repo, "notes.md", f"{WORD}ian and pre{WORD}\n")
    assert push(repo) == EXIT_ALLOWED


def test_commits_already_on_the_remote_are_not_scanned_again(repo: Path, denylist: Path) -> None:
    commit(repo, "old.md", f"{WORD}\n")
    run_git(repo, "push", "--quiet", "origin", "main")
    configure(repo, denylist)
    commit(repo, "new.md", "nothing\n")
    assert push(repo) == EXIT_ALLOWED


def test_deleting_a_branch_pushes_no_content(repo: Path, denylist: Path) -> None:
    configure(repo, denylist)
    updates = io.StringIO(f"(delete) {NO_COMMIT} refs/heads/topic {'1' * 40}\n")
    assert pre_push_main(["origin"], {}, repo, updates) == EXIT_ALLOWED


def test_a_push_to_main_is_refused(repo: Path, denylist: Path) -> None:
    configure(repo, denylist)
    commit(repo, "notes.md", "nothing\n")
    assert push(repo, branch="main") == EXIT_REFUSED


def test_no_denylist_configured_refuses_the_push(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    commit(repo, "notes.md", "nothing\n")
    assert push(repo) == EXIT_REFUSED
    assert "no denylist configured" in capsys.readouterr().err


def test_an_unreadable_denylist_refuses_the_push(repo: Path, tmp_path: Path) -> None:
    configure(repo, tmp_path / "missing.txt")
    commit(repo, "notes.md", "nothing\n")
    assert push(repo) == EXIT_REFUSED


def test_an_empty_denylist_is_an_explicit_choice(repo: Path, tmp_path: Path) -> None:
    empty = tmp_path / "empty.txt"
    empty.write_text("", encoding="utf-8")
    configure(repo, empty)
    commit(repo, "notes.md", f"{WORD}\n")
    assert push(repo) == EXIT_ALLOWED


def test_the_denylist_path_can_come_from_the_environment(repo: Path, denylist: Path) -> None:
    commit(repo, "notes.md", f"{WORD}\n")
    assert push(repo, environ={"DENYLIST": str(denylist)}) == EXIT_REFUSED
