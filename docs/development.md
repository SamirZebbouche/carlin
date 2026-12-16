# Development

## Tools

Python 3.12 and [uv](https://docs.astral.sh/uv/). `uv sync` installs the locked tools; the checks CI runs are:

```sh
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run python tools/check_private_data.py ci
```

CI runs them in one job named `checks`, the status check required on `main`.

## Private data barrier

The repository is public, and Carlin's life folder holds the pilot's private life (see "Life folder" in
[the specification](spec.md)). Two layers keep private data out:

- **Local Git hooks, the real barrier.** `pre-commit` checks the staged files; `pre-push` checks the commits
  about to be pushed and their branch name. Both refuse a word of the pilot's **denylist**, generic personal
  data (profile paths, email addresses, tokens and keys, IPv4 addresses) and any life folder file.
- **CI, the safety net.** It runs the same generic and life folder checks on every tracked file, every commit
  message and the pull request's branch name. It never sees the denylist.

Activate the hooks once per clone:

```sh
git config core.hooksPath .githooks
```

The denylist is a text file kept **outside any repository**: one word per line, matched as a whole word
whatever its case; blank lines and lines starting with `#` are ignored. The hooks read the path in the
`DENYLIST` environment variable, otherwise `DENYLIST.txt` in the folder that contains the repository. Without
a readable denylist holding at least one word, both hooks refuse.
