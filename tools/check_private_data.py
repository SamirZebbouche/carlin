"""Refuse private data in the repository.

Three modes, one set of rules:

- ``ci``: the safety net, run by CI on every push and pull request. It scans every tracked file (path and
  content), every commit message and the pull request's branch name.
- ``pre-commit``: a local Git hook. It scans the staged files.
- ``pre-push``: a local Git hook. It scans the commits about to be pushed (messages, paths, added lines) and
  the branch name they are pushed to.

Every mode refuses:

- a file of Carlin's life folder: anything under ``life/``, or a weight, adapter, database or log file
  anywhere (see "Life folder" in docs/spec.md);
- generic personal data: a user profile path, an email address (reserved example domains and ``noreply``
  addresses excepted), a token or key, an IPv4 address.

The two hooks also refuse every word of the pilot's **denylist**, a file kept outside any repository: the
``DENYLIST`` environment variable gives its path, otherwise ``DENYLIST.txt`` next to the repository folder.
One word per line, matched as a whole word whatever its case; blank lines and lines starting with ``#`` are
ignored. Without a denylist the hooks refuse, so that a missing file cannot pass for a clean change. CI never
sees the denylist: on a public repository, the hooks are the real barrier and CI the safety net.

Nothing this script prints contains a match: it says where something was found, with matches masked.
"""

import os
import re
import subprocess
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

SELF = "tools/check_private_data.py"
DENYLIST_VARIABLE = "DENYLIST"
DENYLIST_FILE = "DENYLIST.txt"
LIFE_FOLDER_PREFIX = "life/"
LIFE_FOLDER_SUFFIXES = (
    ".safetensors",
    ".gguf",
    ".pt",
    ".pth",
    ".ckpt",
    ".bin",
    ".sqlite",
    ".sqlite3",
    ".db",
    ".log",
)
MASK = "***"
NO_COMMIT = "0" * 40

EXIT_CLEAN = 0
EXIT_PRIVATE_DATA = 1
EXIT_USAGE = 2

GENERIC_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Windows profile path", re.compile(r"(?i)\b[A-Z]:\\Users\\(?!<|%|\$)[^\\\s\"']+")),
    ("Linux or macOS home path", re.compile(r"(?:/home/|/Users/)(?!<)[A-Za-z0-9._-]+")),
    ("email address", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{10,}")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("IPv4 address", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")),
)
ALLOWED_EMAIL = re.compile(
    r"(?i)^(?:no-?reply@.+|.+@(?:[A-Za-z0-9-]+\.)*(?:example\.(?:com|org|net)|example|invalid|test))$"
)


@dataclass(frozen=True)
class Text:
    """A piece of text to scan, and where it comes from."""

    label: str
    content: str
    generic: bool = True


@dataclass(frozen=True)
class Finding:
    """Where something private was found, with every match masked."""

    where: str
    what: str


class DenylistMissingError(Exception):
    """The hooks need the pilot's denylist and could not read it."""


def parse_denylist(raw: str) -> tuple[str, ...]:
    """Read the denylist: one word per line, skipping blank lines and comments."""
    lines = (line.strip() for line in raw.splitlines())
    return tuple(line for line in lines if line and not line.startswith("#"))


def compile_denylist(words: Iterable[str]) -> re.Pattern[str]:
    """Match any word, whatever its case, but never inside a longer word."""
    alternatives = "|".join(re.escape(word) for word in sorted(words, key=len, reverse=True))
    return re.compile(rf"(?<!\w)(?:{alternatives})(?!\w)", re.IGNORECASE)


def denylist_path(environ: Mapping[str, str], root: Path) -> Path:
    configured = environ.get(DENYLIST_VARIABLE, "")
    return Path(configured) if configured else root.resolve().parent / DENYLIST_FILE


def load_denylist(environ: Mapping[str, str], root: Path) -> re.Pattern[str]:
    path = denylist_path(environ, root)
    try:
        words = parse_denylist(path.read_text(encoding="utf-8-sig"))
    except OSError as error:
        raise DenylistMissingError(f"cannot read the denylist at {path}") from error
    if not words:
        raise DenylistMissingError(f"the denylist at {path} holds no word")
    return compile_denylist(words)


def life_folder_files(paths: Iterable[str]) -> list[str]:
    """Return the paths that belong to the life folder."""
    return [
        path
        for path in paths
        if path.startswith(LIFE_FOLDER_PREFIX) or path.lower().endswith(LIFE_FOLDER_SUFFIXES)
    ]


def generic_matches(line: str) -> list[str]:
    """Name every kind of generic personal data the line holds."""
    kinds = []
    for name, pattern in GENERIC_PATTERNS:
        matches = pattern.findall(line)
        if name == "email address":
            matches = [match for match in matches if not ALLOWED_EMAIL.match(match)]
        if matches:
            kinds.append(name)
    return kinds


def mask(text: str, denylist: re.Pattern[str] | None) -> str:
    masked = denylist.sub(MASK, text) if denylist else text
    for _, pattern in GENERIC_PATTERNS:
        masked = pattern.sub(MASK, masked)
    return masked


def scan(texts: Iterable[Text], denylist: re.Pattern[str] | None) -> list[Finding]:
    findings = []
    for text in texts:
        where = mask(text.label, denylist)
        for number, line in enumerate(text.content.splitlines(), start=1):
            if denylist and denylist.search(line):
                findings.append(Finding(f"{where}:{number}", "denylist word"))
            if text.generic:
                findings.extend(Finding(f"{where}:{number}", kind) for kind in generic_matches(line))
    return findings


def git(root: Path, *arguments: str) -> str:
    completed = subprocess.run(  # noqa: S603 - fixed git arguments, no shell
        ["git", "-C", str(root), *arguments],  # noqa: S607 - git is resolved from PATH, as everywhere in CI
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return completed.stdout


def file_texts(path: str, content: str | None) -> list[Text]:
    """The path itself, then the content when it is text."""
    texts = [Text(f"path {path}", path)]
    if content is not None:
        texts.append(Text(path, content, generic=path != SELF))
    return texts


def read_text(data: bytes) -> str | None:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None  # binary content: the life folder rule already refuses weights and databases


def branch_text(name: str) -> list[Text]:
    return [Text("branch name", name)] if name else []


def ci_texts(root: Path, environ: Mapping[str, str]) -> tuple[list[str], list[Text]]:
    paths = [path for path in git(root, "ls-files", "-z").split("\0") if path]
    texts: list[Text] = []
    for path in paths:
        texts.extend(file_texts(path, read_text((root / path).read_bytes())))
    for record in git(root, "log", "--format=%h%x00%B%x1e").split("\x1e"):
        short_hash, _, message = record.strip("\n").partition("\0")
        if short_hash:
            texts.append(Text(f"commit message {short_hash}", message))
    texts.extend(branch_text(environ.get("GITHUB_HEAD_REF", "")))
    return paths, texts


def staged_texts(root: Path) -> tuple[list[str], list[Text]]:
    output = git(root, "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    paths = [path for path in output.split("\0") if path]
    texts: list[Text] = []
    for path in paths:
        blob = subprocess.run(  # noqa: S603 - fixed git arguments, no shell
            ["git", "-C", str(root), "show", f":{path}"],  # noqa: S607 - git is resolved from PATH
            check=True,
            capture_output=True,
        ).stdout
        texts.extend(file_texts(path, read_text(blob)))
    return paths, texts


def commit_texts(root: Path, commit: str) -> tuple[list[str], list[Text]]:
    short_hash = git(root, "rev-parse", "--short", commit).strip()
    texts = [Text(f"commit message {short_hash}", git(root, "log", "-1", "--format=%B", commit))]
    paths: list[str] = []
    added: dict[str, list[str]] = {}
    current = ""
    diff = git(root, "show", "--format=", "--unified=0", "--no-color", "--no-renames", "--root", commit)
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = line[len("+++ b/") :] if line.startswith("+++ b/") else ""
            if current:
                paths.append(current)
                added.setdefault(current, [])
        elif line.startswith("+") and current:
            added[current].append(line[1:])
    for path in paths:
        texts.append(Text(f"path {path}", path))
        texts.append(Text(f"commit {short_hash} {path}", "\n".join(added[path]), generic=path != SELF))
    return paths, texts


def pushed_texts(root: Path, stdin: TextIO) -> tuple[list[str], list[Text]]:
    paths: list[str] = []
    texts: list[Text] = []
    for line in stdin.read().splitlines():
        fields = line.split()
        if len(fields) != 4:
            continue
        _, local_sha, remote_ref, remote_sha = fields
        if local_sha == NO_COMMIT:
            continue  # a deletion pushes no content
        texts.extend(branch_text(remote_ref.removeprefix("refs/heads/")))
        if remote_sha == NO_COMMIT:
            commits = git(root, "rev-list", local_sha, "--not", "--remotes").split()
        else:
            commits = git(root, "rev-list", f"{remote_sha}..{local_sha}").split()
        for commit in commits:
            commit_paths, commit_text = commit_texts(root, commit)
            paths.extend(commit_paths)
            texts.extend(commit_text)
    return paths, texts


def report(paths: Sequence[str], texts: Sequence[Text], denylist: re.Pattern[str] | None) -> int:
    status = EXIT_CLEAN
    for path in life_folder_files(paths):
        print(f"life folder file: {mask(path, denylist)}")
        status = EXIT_PRIVATE_DATA
    for finding in scan(texts, denylist):
        print(f"{finding.where}: {finding.what}")
        status = EXIT_PRIVATE_DATA
    if status == EXIT_CLEAN:
        print(f"no private data in {len(texts)} texts")
    else:
        print("private data found: remove it before going on")
    return status


def main(arguments: Sequence[str], environ: Mapping[str, str], root: Path, stdin: TextIO) -> int:
    mode = arguments[0] if arguments else ""
    try:
        match mode:
            case "ci":
                paths, texts = ci_texts(root, environ)
                return report(paths, texts, None)
            case "pre-commit":
                denylist = load_denylist(environ, root)
                paths, texts = staged_texts(root)
                return report(paths, texts, denylist)
            case "pre-push":
                denylist = load_denylist(environ, root)
                paths, texts = pushed_texts(root, stdin)
                return report(paths, texts, denylist)
            case _:
                print("usage: check_private_data.py ci|pre-commit|pre-push", file=sys.stderr)
                return EXIT_USAGE
    except DenylistMissingError as error:
        print(
            f"error: {error}; set {DENYLIST_VARIABLE} or create {DENYLIST_FILE} next to the repository",
            file=sys.stderr,
        )
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], os.environ, Path.cwd(), sys.stdin))
