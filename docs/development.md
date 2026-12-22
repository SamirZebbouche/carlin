# Development

## Layout

Carlin's code lives in `src/carlin/`, its tests in `tests/`, the repository's own tooling in `tools/` and
`.githooks/`.

The specification is layered by stability: [spec.md](spec.md), the entry file, almost never changes; `spec/`
holds one file per main subject, and `spec/details/` the technical detail that changes often. The entry file
maps them all, in a diagram and a table: `tests/test_spec_map.py` fails when a specification file is missing
from the map, or when the map links to a file that is not there.

## The skeleton

Carlin runs on a fake model for now, without PyTorch or a GPU: the model and the mentor are ports
(`model.py`, `mentor.py`), with fakes behind them; the mentor also plays the judge of the morning exam
(`exam.py`). The frame (`frame.py`) runs one cycle in the specification's order: the day (`day.py`), its
games played in the sandbox (`games.py`), ended by the mentor's lessons, sent only where the pilot agreed
(`agreements.py`); the night's sleep cycles (`night.py`); the morning exam (`exam.py`, with the game exam in
`game_exam.py`) and the regression gate (`morning.py`); then waking (`waking.py`). It holds the off switch
(`off_switch.py`) and looks at it before every step. Each adopted state is a version in the life folder (`versions.py`), and every
night is logged there. `tests/test_full_cycle.py` runs whole cycles end to end.

## Tools

Python 3.12 and [uv](https://docs.astral.sh/uv/). `uv sync` installs the locked tools; the checks CI runs are:

```sh
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run python tools/check_private_data.py
```

CI runs them in one job named `checks`, a status check required on `main`.

## Private data

The repository is public, and Carlin's life folder holds the pilot's private life (see "Life folder" in
[the specification](spec.md)). `tools/check_private_data.py` is the safety net: on every tracked file, every
commit message and the pull request's branch name, it refuses any life folder file and generic personal data
(profile paths, email addresses, tokens and keys, IPv4 addresses). It knows no name: the pilot's denylist is
enforced before a push, by a local hook, and never enters the repository.

## Guarded paths

Some files are the repository's guardrails: the agent instructions and settings, the hooks, CI and the
licence. `.githooks/guarded-paths.txt` lists them, the single source read by `.githooks/guardrails.py`.
Three guards make changing one a conscious act of the pilot:

- **In an agent session**, a `PreToolUse` hook (`.claude/settings.json`) asks the pilot before any edit to a
  guarded path. When it cannot read the tool call, it asks too.
- **In CI**, the `guarded-paths` job, a status check required on `main`, fails a pull request that changes a
  guarded path until the pilot sets the `guardrails-ack` label on it. It runs in a workflow of its own
  (`.github/workflows/guardrails.yml`), so setting or removing the label reruns this job alone. Only the
  pilot acknowledges: an agent never sets that label.
- **Before a push**, the `pre-push` hook refuses a push to `main`, and a push whose new commits (diff, file
  names, messages) or branch name hold a word of the pilot's denylist. It reports where, never the word.

Activate the hooks once per clone, and point them at the denylist, a file kept outside any repository, one
word or phrase per line, matched as a whole word whatever its case:

```sh
git config core.hooksPath .githooks
git config hooks.denylist <path to the denylist>
```

The path can also come from the `DENYLIST` environment variable. With no path configured, or an unreadable
file, the hook refuses every push; an empty file is an explicit choice. Never bypass it with `--no-verify`:
rewrite the offending commit in generic words instead.
