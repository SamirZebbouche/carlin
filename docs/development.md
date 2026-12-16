# Development

## Tools

Python 3.12 and [uv](https://docs.astral.sh/uv/). `uv sync` installs the locked tools; the checks CI runs are:

```sh
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run python tools/check_private_data.py
```

CI runs them in one job named `checks`, the status check required on `main`.

## Private data

The repository is public, and Carlin's life folder holds the pilot's private life (see "Life folder" in
[the specification](spec.md)). `tools/check_private_data.py` is the safety net: on every tracked file, every
commit message and the pull request's branch name, it refuses any life folder file and generic personal data
(profile paths, email addresses, tokens and keys, IPv4 addresses). It knows no name: the pilot's denylist is
enforced before a push, by a local hook, and never enters the repository.
