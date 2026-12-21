"""The recorder's command line: start, stop, toggle, status, check."""

import argparse
import os
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path

from call_recorder.control import Heartbeat, RecorderControl, RecorderState
from call_recorder.folder import RecordingsInRepositoryError, recordings_folder
from call_recorder.recording import (
    ASSISTANT,
    PILOT,
    CallAudio,
    CallAudioError,
    new_session_folder,
    record,
)
from call_recorder.separation import LEAK_LIMIT, MIN_SPEAKING_SECONDS, measure, read_track

EXIT_OK = 0
EXIT_REFUSED = 1
EXIT_NOT_SEPARATED = 1

# What the pilot reads, gathered here.
MESSAGES = {
    "already_running": "A recorder is already running: {session}",
    "not_running": "No recorder is running.",
    "running": "Recording: {session}",
    "recording": "Recording to {session}\n  pilot:     {pilot}\n  assistant: {assistant}\n"
    "Stop with Ctrl+C, or with: record_call.py stop",
    "stop_requested": "Stop requested: {session}",
    "started": "Recorder started in the background.",
    "saved": "Saved {duration:.1f} s to {session}",
    "refused": "Refused: {reason}",
    "no_session": "No recording in {root}",
    "levels": "{session}\n  pilot:     {pilot:.1f} dBFS\n  assistant: {assistant:.1f} dBFS",
    "separated": "Separated: the pilot's track does not follow the assistant's (leak {leak:.2f} < {limit}).",
    "leaking": "Not separated: the microphone hears the assistant {delay:.0f} ms later (leak {leak:.2f} >= "
    "{limit}). Use headphones.",
    "unmeasured": "Cannot judge: the assistant spoke for less than {seconds:.0f} s.",
}

BACKGROUND_OUTPUT = "background-output.txt"
"""What the last recorder started by ``toggle`` printed, errors included, in the recordings folder."""

Spawn = Callable[[Sequence[str], Path], None]
AudioFactory = Callable[[], CallAudio]


def main(
    argv: Sequence[str],
    environ: Mapping[str, str],
    audio_factory: AudioFactory | None = None,
    spawn: Spawn | None = None,
    script: str | None = None,
) -> int:
    arguments = _parser().parse_args(argv)
    try:
        root = recordings_folder(environ, arguments.folder)
    except RecordingsInRepositoryError as error:
        print(MESSAGES["refused"].format(reason=error), file=sys.stderr)
        return EXIT_REFUSED
    control = RecorderControl(root)
    command: str = arguments.command
    if command == "status":
        return _status(control)
    if command == "stop":
        return _stop(control)
    if command == "check":
        return _check(root, arguments.session)
    if command == "toggle":
        if control.running(time.time()) is not None:
            return _stop(control)
        spawn_start = spawn or _spawn_detached
        root.mkdir(parents=True, exist_ok=True)
        command_line = [sys.executable, script or sys.argv[0], "start", "--folder", str(root)]
        spawn_start(command_line, root / BACKGROUND_OUTPUT)
        print(MESSAGES["started"])
        return EXIT_OK
    return _start(control, root, arguments.duration, audio_factory or _wasapi_audio)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="record_call.py", description="Record a voice call in two tracks.")
    parser.add_argument("--folder", type=Path, help="where recordings go (default: in the life folder)")
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("start", help="record until stopped")
    start.add_argument("--folder", type=Path, default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    start.add_argument("--duration", type=float, help="stop by itself after this many seconds")
    for name, text in (
        ("stop", "stop the running recorder"),
        ("toggle", "stop the running recorder, or start one in the background"),
        ("status", "say whether a recorder is running"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("--folder", type=Path, default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    check = commands.add_parser("check", help="measure whether a recording's two tracks are separate")
    check.add_argument("--folder", type=Path, default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    check.add_argument("session", type=Path, nargs="?", help="a session folder (default: the latest)")
    return parser


def _status(control: RecorderControl) -> int:
    state = control.running(time.time())
    print(MESSAGES["running"].format(session=state.session) if state else MESSAGES["not_running"])
    return EXIT_OK


def _stop(control: RecorderControl) -> int:
    state = control.running(time.time())
    if state is None:
        print(MESSAGES["not_running"])
        return EXIT_OK
    control.request_stop()
    print(MESSAGES["stop_requested"].format(session=state.session))
    return EXIT_OK


def _start(control: RecorderControl, root: Path, duration: float | None, audio_factory: AudioFactory) -> int:
    state = control.running(time.time())
    if state is not None:
        print(MESSAGES["already_running"].format(session=state.session), file=sys.stderr)
        return EXIT_REFUSED
    root.mkdir(parents=True, exist_ok=True)
    control.clear()
    try:
        audio = audio_factory()
    except CallAudioError as error:
        print(MESSAGES["refused"].format(reason=error), file=sys.stderr)
        return EXIT_REFUSED
    started_at = datetime.now().astimezone()
    folder = new_session_folder(root, started_at)
    now = time.time()
    heartbeat = Heartbeat(
        control,
        RecorderState(pid=os.getpid(), session=str(folder), heartbeat=now),
        None if duration is None else now + duration,
    )
    formats = audio.formats
    print(
        MESSAGES["recording"].format(
            session=folder, pilot=formats["pilot"].device, assistant=formats["assistant"].device
        ),
        flush=True,
    )
    try:
        summary = record(
            audio, folder, time.monotonic, started_at, lambda: heartbeat.should_stop(time.time())
        )
    except CallAudioError as error:
        print(MESSAGES["refused"].format(reason=error), file=sys.stderr)
        return EXIT_REFUSED
    finally:
        control.clear()
    print(MESSAGES["saved"].format(duration=summary.duration_seconds, session=summary.folder))
    return EXIT_OK


def _check(root: Path, session: Path | None) -> int:
    if session is None:
        sessions = sorted(path for path in root.glob("*") if path.is_dir()) if root.is_dir() else []
        if not sessions:
            print(MESSAGES["no_session"].format(root=root), file=sys.stderr)
            return EXIT_NOT_SEPARATED
        session = sessions[-1]
    pilot, rate = read_track(session / f"{PILOT}.wav")
    assistant, _ = read_track(session / f"{ASSISTANT}.wav")
    result = measure(pilot, assistant, rate)
    print(
        MESSAGES["levels"].format(session=session, pilot=result.pilot_dbfs, assistant=result.assistant_dbfs)
    )
    if result.leak is None:
        print(MESSAGES["unmeasured"].format(seconds=MIN_SPEAKING_SECONDS))
        return EXIT_NOT_SEPARATED
    if result.separated:
        print(MESSAGES["separated"].format(leak=result.leak, limit=LEAK_LIMIT))
        return EXIT_OK
    print(MESSAGES["leaking"].format(delay=result.delay_seconds * 1000, leak=result.leak, limit=LEAK_LIMIT))
    return EXIT_NOT_SEPARATED


def _wasapi_audio() -> CallAudio:
    from call_recorder.devices import WasapiCallAudio  # Windows only: imported when recording

    return WasapiCallAudio()


def _spawn_detached(command: Sequence[str], output: Path) -> None:
    """Start the recorder in its own process, detached from this console, so ``toggle`` returns at once."""
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    with output.open("w", encoding="utf-8") as log:
        subprocess.Popen(  # noqa: S603 - our own interpreter and script, no shell
            list(command),
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=flags,
            close_fds=True,
        )
