# Development

## Layout

Carlin's code lives in `src/carlin/`, its tests in `tests/`, the repository's own tooling in `tools/` and
`.githooks/`. The call recorder, a tool of its own, lives in `tools/call_recorder/`.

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

## Call recorder

`tools/record_call.py` records the pilot's voice calls with an assistant on this PC, on Windows, as **two
separate, synchronised tracks**: the pilot's microphone, and the PC's output captured in WASAPI loopback,
where the assistant speaks. Each track is a mono 16-bit WAV at 24 kHz, Moshi's rate. A call recording is a
real trace of the pilot: it goes to the life folder, never into the repository (F12).

```sh
uv run python tools/record_call.py start                 # until Ctrl+C or `stop`
uv run python tools/record_call.py start --duration 30   # stops by itself
uv run python tools/record_call.py stop
uv run python tools/record_call.py toggle                # stop the running recorder, or start one in the background
uv run python tools/record_call.py status
uv run python tools/record_call.py check [SESSION]       # are the two tracks separate? (default: the latest)
```

- **Where**: `recordings/calls/` in the life folder, `$CARLIN_LIFE_FOLDER`, or `~/Carlin/life` when it is
  unset; `--folder` overrides it. A folder inside a Git working copy is refused. Each recording is a folder
  named after its start time, holding `pilot.wav`, `assistant.wav` and `session.json` (devices, rates, and
  how much silence was added or audio dropped to keep the tracks in step).
- **Devices**: the default WASAPI microphone and the default output, as Windows has them when recording
  starts. The loopback captures everything the PC plays, not only the assistant.
- **In step**: each chunk is placed by the time it arrived on one shared clock. A track that falls behind
  (the loopback delivers nothing while nothing plays) is filled with silence; one that runs ahead drops its
  oldest samples; jitter under 50 ms is left alone. Both tracks end with the same length.
- **Separate**: the recorder never mixes the tracks, but a microphone near loudspeakers hears the assistant
  too. `check` measures that leak, the correlation of the two tracks' loudness while the assistant speaks,
  and fails above 0.5. Wear headphones for recordings meant to be clean.
- **A keyboard shortcut**: a Windows shortcut can carry a hotkey. This one toggles the recorder with
  Ctrl+Alt+R (run once in PowerShell, from the repository root):

  ```powershell
  $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut("$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Carlin call recorder.lnk")
  $shortcut.TargetPath = (Get-Command uv).Source
  $shortcut.Arguments = "run --directory `"$PWD`" python tools/record_call.py toggle"
  $shortcut.WindowStyle = 7
  $shortcut.Hotkey = "CTRL+ALT+R"
  $shortcut.Save()
  ```

  A recorder started this way writes what it prints to `background-output.txt` in the recordings folder.
- **Not detected automatically**: Windows can say which application holds the microphone, but not whether
  it is in a call with an assistant (a browser holds it for any site), so the recorder starts and stops only
  when asked.

Its dependencies form the `recorder` group, installed by default: `sounddevice` (PortAudio) for the
microphone and `soundcard` for the loopback, both Windows only, `soxr` to resample, and `numpy`. Its tests run everywhere,
on fake devices; only the WASAPI adapter (`tools/call_recorder/devices.py`) needs Windows and real devices.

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
