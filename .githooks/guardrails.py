"""Guard the guardrails.

The guarded paths are listed in ``guarded-paths.txt``, next to this file: the single source of truth. Three
guards use this module, so that changing a guardrail always takes a conscious act of the pilot:

- ``session``: a Claude Code ``PreToolUse`` hook. Before an edit to a guarded path, the session asks the
  pilot. Anything it cannot read also asks: it fails closed.
- ``ci``: a CI step. A pull request that changes a guarded path fails until the pilot sets the
  ``guardrails-ack`` label on it. The agent never sets that label.
- ``pre-push``: a local Git hook. It refuses a push to ``main``, and a push whose new commits (diff, file
  names, messages) or branch name carry a word of the pilot's denylist. The denylist is a file kept outside
  any repository; its path comes from ``git config hooks.denylist <path>``, otherwise the ``DENYLIST``
  environment variable. No path configured, or an unreadable file, refuses the push; an empty list is an
  explicit choice. A finding says where it is, never the word.
"""

import json
import os
import re
import subprocess
import sys
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import TextIO

GUARDED_PATHS_FILE = Path(__file__).with_name("guarded-paths.txt")
ACK_LABEL = "guardrails-ack"
MAIN_REF = "refs/heads/main"
NO_COMMIT = "0" * 40
DENYLIST_SETTING = "hooks.denylist"
DENYLIST_VARIABLE = "DENYLIST"
MASK = "***"

EXIT_ALLOWED = 0
EXIT_REFUSED = 1


# --- guarded paths -------------------------------------------------------------------------------------


def parse_guarded_paths(text: str) -> tuple[str, ...]:
    lines = (line.strip() for line in text.splitlines())
    return tuple(line for line in lines if line and not line.startswith("#"))


def load_guarded_paths() -> tuple[str, ...]:
    return parse_guarded_paths(GUARDED_PATHS_FILE.read_text(encoding="utf-8"))


def is_guarded(relative_path: str, guarded: Iterable[str]) -> bool:
    """Whether a path, relative to the repository root, is a guardrail."""
    path = PurePosixPath(relative_path.replace("\\", "/")).as_posix()
    return any(path.startswith(entry) if entry.endswith("/") else path == entry for entry in guarded)


# --- session guard -------------------------------------------------------------------------------------


def ask(reason: str) -> str:
    decision = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }
    return json.dumps(decision)


def repository_root(path: Path, project: Path) -> Path:
    """The root of the repository or worktree holding ``path``, searched up to the project root."""
    for folder in path.parents:
        if (folder / ".git").exists():
            return folder
        if folder == project:
            break
    return project


def session_decision(payload_text: str, project_dir: str, guarded: Iterable[str]) -> str | None:
    """The hook's answer: an ``ask`` decision, or ``None`` to let the edit through."""
    try:
        payload = json.loads(payload_text)
    except ValueError:
        return ask("The guardrails hook could not read the tool call: confirm this edit.")
    tool_input = payload.get("tool_input") if isinstance(payload, dict) else None
    file_path = None
    if isinstance(tool_input, dict):
        file_path = tool_input.get("file_path") or tool_input.get("notebook_path")
    project_text = project_dir or (payload.get("cwd") if isinstance(payload, dict) else None)
    if not isinstance(file_path, str) or not file_path or not isinstance(project_text, str):
        return ask("The guardrails hook could not tell which file is edited: confirm this edit.")
    project = Path(os.path.abspath(project_text))
    path = Path(os.path.abspath(project / file_path))
    if not path.is_relative_to(project):
        return None  # outside the project: never a guardrail of this repository
    relative = path.relative_to(repository_root(path, project)).as_posix()
    if is_guarded(relative, guarded):
        return ask(f"{relative} is a guarded path: changing a guardrail needs the pilot's ratification.")
    return None


def session_main(stdin: TextIO, environ: Mapping[str, str]) -> int:
    try:
        decision = session_decision(stdin.read(), environ.get("CLAUDE_PROJECT_DIR", ""), load_guarded_paths())
    except Exception:  # the hook must answer whatever happens: an unexpected failure asks the pilot
        decision = ask("The guardrails hook failed: confirm this edit.")
    if decision is not None:
        print(decision)
    return EXIT_ALLOWED


# --- CI guard ------------------------------------------------------------------------------------------


def git(root: Path, *arguments: str) -> str:
    completed = subprocess.run(  # noqa: S603 - fixed git arguments, no shell
        ["git", "-c", "core.quotePath=false", "-C", str(root), *arguments],  # noqa: S607 - git from PATH
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return completed.stdout


def parse_labels(text: str) -> frozenset[str]:
    try:
        labels = json.loads(text or "[]")
    except ValueError:
        return frozenset()
    if not isinstance(labels, list):
        return frozenset()
    return frozenset(label for label in labels if isinstance(label, str))


def ci_main(environ: Mapping[str, str], root: Path, guarded: Iterable[str]) -> int:
    if environ.get("GITHUB_EVENT_NAME") != "pull_request":
        print("not a pull request: no guarded path to acknowledge")
        return EXIT_ALLOWED
    base = environ["GITHUB_BASE_REF"]
    changed = git(root, "diff", "--name-only", f"origin/{base}...HEAD").splitlines()
    touched = [path for path in changed if path and is_guarded(path, guarded)]
    if not touched:
        print("no guarded path changed")
        return EXIT_ALLOWED
    for path in touched:
        print(f"guarded path changed: {path}")
    if ACK_LABEL in parse_labels(environ.get("PR_LABELS", "")):
        print(f"acknowledged by the {ACK_LABEL} label")
        return EXIT_ALLOWED
    print(f"refused: only the pilot acknowledges a guardrail change, by setting the {ACK_LABEL} label")
    return EXIT_REFUSED


# --- pre-push guard ------------------------------------------------------------------------------------


class DenylistError(Exception):
    """The denylist is not configured, or cannot be read."""


def parse_denylist(text: str) -> tuple[str, ...]:
    lines = (line.strip() for line in text.splitlines())
    return tuple(line for line in lines if line and not line.startswith("#"))


def compile_denylist(words: Sequence[str]) -> re.Pattern[str] | None:
    """Match any word as a whole word, whatever its case; ``None`` for an empty list."""
    if not words:
        return None
    alternatives = "|".join(re.escape(word) for word in sorted(words, key=len, reverse=True))
    return re.compile(rf"(?<!\w)(?:{alternatives})(?!\w)", re.IGNORECASE)


def denylist_location(environ: Mapping[str, str], root: Path) -> str:
    completed = subprocess.run(  # noqa: S603 - fixed git arguments, no shell
        ["git", "-C", str(root), "config", "--get", DENYLIST_SETTING],  # noqa: S607 - git from PATH
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return completed.stdout.strip() or environ.get(DENYLIST_VARIABLE, "")


def load_denylist(environ: Mapping[str, str], root: Path) -> re.Pattern[str] | None:
    location = denylist_location(environ, root)
    if not location:
        raise DenylistError(f"no denylist configured: run git config {DENYLIST_SETTING} <path>")
    try:
        text = Path(location).read_text(encoding="utf-8-sig")
    except OSError as error:
        raise DenylistError(f"the denylist set in {DENYLIST_SETTING} cannot be read") from error
    return compile_denylist(parse_denylist(text))


def commit_findings(root: Path, commit: str, denylist: re.Pattern[str]) -> list[str]:
    short = git(root, "rev-parse", "--short", commit).strip()
    findings = []
    for number, line in enumerate(git(root, "log", "-1", "--format=%B", commit).splitlines(), start=1):
        if denylist.search(line):
            findings.append(f"commit {short} message, line {number}")
    current = ""
    number = 0
    diff = git(root, "show", "--format=", "--unified=0", "--no-color", "--no-renames", "--root", commit)
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = line.removeprefix("+++ b/") if line.startswith("+++ b/") else ""
            if current and denylist.search(current):
                findings.append(f"commit {short} file name {denylist.sub(MASK, current)}")
        elif line.startswith("@@"):
            match = re.search(r"\+(\d+)", line)
            number = int(match.group(1)) if match else 0
        elif line.startswith("+") and current:
            if denylist.search(line[1:]):
                findings.append(f"commit {short} {denylist.sub(MASK, current)}:{number}")
            number += 1
    return findings


def pre_push_main(arguments: Sequence[str], environ: Mapping[str, str], root: Path, stdin: TextIO) -> int:
    remote = arguments[0] if arguments else "origin"
    updates = [line.split() for line in stdin.read().splitlines() if len(line.split()) == 4]
    refused: list[str] = []
    for _, _, remote_ref, _ in updates:
        if remote_ref == MAIN_REF:
            refused.append("a push to main: main moves only through a reviewed pull request")
    if not refused:
        try:
            denylist = load_denylist(environ, root)
        except DenylistError as error:
            refused.append(str(error))
            denylist = None
        if denylist is not None:
            for _, local_sha, remote_ref, _ in updates:
                if local_sha == NO_COMMIT:
                    continue  # a deletion pushes no content
                if denylist.search(remote_ref.removeprefix("refs/heads/")):
                    refused.append("branch name")
                commits = git(root, "rev-list", local_sha, "--not", f"--remotes={remote}").split()
                for commit in commits:
                    refused.extend(commit_findings(root, commit, denylist))
    for reason in refused:
        print(f"push refused: {reason}", file=sys.stderr)
    if refused:
        print("reword those commits generically and push again; never bypass this hook", file=sys.stderr)
        return EXIT_REFUSED
    return EXIT_ALLOWED


def main(arguments: Sequence[str], environ: Mapping[str, str], root: Path, stdin: TextIO) -> int:
    mode, rest = (arguments[0], arguments[1:]) if arguments else ("", [])
    match mode:
        case "session":
            return session_main(stdin, environ)
        case "ci":
            return ci_main(environ, root, load_guarded_paths())
        case "pre-push":
            return pre_push_main(rest, environ, root, stdin)
        case _:
            print("usage: guardrails.py session|ci|pre-push [remote url]", file=sys.stderr)
            return EXIT_REFUSED


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], os.environ, Path.cwd(), sys.stdin))
