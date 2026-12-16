"""Refuse private data in the repository.

CI runs this check on every push and pull request, over every tracked file (path and content), every commit
message and the pull request's branch name. It refuses:

- a file of Carlin's life folder: anything under ``life/``, or a weight, adapter, database or log file
  anywhere (see "Life folder" in docs/spec.md);
- generic personal data: a user profile path, an email address (reserved example domains and ``noreply``
  addresses excepted), a token or key, an IPv4 address.

It is the safety net. It knows no name: the pilot's denylist is enforced before a push, by a local hook.
Nothing this script prints contains a match: it says where something was found, with matches masked.
"""

import os
import re
import subprocess
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

SELF = "tools/check_private_data.py"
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

EXIT_CLEAN = 0
EXIT_PRIVATE_DATA = 1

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


def mask(text: str) -> str:
    for _, pattern in GENERIC_PATTERNS:
        text = pattern.sub(MASK, text)
    return text


def scan(texts: Iterable[Text]) -> list[Finding]:
    findings: list[Finding] = []
    for text in texts:
        if not text.generic:
            continue
        where = mask(text.label)
        for number, line in enumerate(text.content.splitlines(), start=1):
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


def read_text(data: bytes) -> str | None:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None  # binary content: the life folder rule already refuses weights and databases


def repository_texts(root: Path, environ: Mapping[str, str]) -> tuple[list[str], list[Text]]:
    paths = [path for path in git(root, "ls-files", "-z").split("\0") if path]
    texts: list[Text] = []
    for path in paths:
        texts.append(Text(f"path {path}", path))
        content = read_text((root / path).read_bytes())
        if content is not None:
            texts.append(Text(path, content, generic=path != SELF))
    for record in git(root, "log", "--format=%h%x00%B%x1e").split("\x1e"):
        short_hash, _, message = record.strip("\n").partition("\0")
        if short_hash:
            texts.append(Text(f"commit message {short_hash}", message))
    branch = environ.get("GITHUB_HEAD_REF", "")
    if branch:
        texts.append(Text("branch name", branch))
    return paths, texts


def report(paths: Sequence[str], texts: Sequence[Text]) -> int:
    status = EXIT_CLEAN
    for path in life_folder_files(paths):
        print(f"life folder file: {mask(path)}")
        status = EXIT_PRIVATE_DATA
    for finding in scan(texts):
        print(f"{finding.where}: {finding.what}")
        status = EXIT_PRIVATE_DATA
    if status == EXIT_CLEAN:
        print(f"no private data in {len(paths)} files and their history")
    else:
        print("private data found: remove it before going on")
    return status


def main(environ: Mapping[str, str], root: Path) -> int:
    paths, texts = repository_texts(root, environ)
    return report(paths, texts)


if __name__ == "__main__":
    sys.exit(main(os.environ, Path.cwd()))
