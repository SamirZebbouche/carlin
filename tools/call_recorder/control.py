"""Start and stop a recorder from another command: a heartbeat file, and a stop request file.

The running recorder rewrites ``recorder.json`` every second; a state whose heartbeat is older than a few
seconds belongs to a recorder that died, and is ignored. ``stop`` drops a ``stop-request`` file, which the
recorder sees within a second, and removes when it has finished.
"""

import json
from dataclasses import dataclass
from pathlib import Path

STATE_FILE = "recorder.json"
STOP_REQUEST_FILE = "stop-request"
HEARTBEAT_SECONDS = 1.0
STALE_AFTER_SECONDS = 5.0


@dataclass(frozen=True)
class RecorderState:
    pid: int
    session: str
    heartbeat: float


class RecorderControl:
    def __init__(self, root: Path) -> None:
        self._state = root / STATE_FILE
        self._stop_request = root / STOP_REQUEST_FILE

    def running(self, now: float) -> RecorderState | None:
        """The running recorder's state, or ``None`` when there is none or its heartbeat is stale."""
        try:
            raw = json.loads(self._state.read_text(encoding="utf-8"))
            state = RecorderState(
                pid=int(raw["pid"]), session=str(raw["session"]), heartbeat=float(raw["heartbeat"])
            )
        except (OSError, ValueError, KeyError, TypeError):
            return None
        return state if now - state.heartbeat <= STALE_AFTER_SECONDS else None

    def beat(self, state: RecorderState) -> None:
        """Record that the recorder is alive; the file is swapped in whole, never half-written."""
        staged = self._state.with_name(self._state.name + ".tmp")
        staged.write_text(
            json.dumps({"pid": state.pid, "session": state.session, "heartbeat": state.heartbeat}),
            encoding="utf-8",
        )
        staged.replace(self._state)

    def request_stop(self) -> None:
        self._stop_request.touch()

    def stop_requested(self) -> bool:
        return self._stop_request.exists()

    def clear(self) -> None:
        """Forget the recorder's state and any pending stop request."""
        self._state.unlink(missing_ok=True)
        self._stop_request.unlink(missing_ok=True)


class Heartbeat:
    """Decides when the recorder beats and whether it should stop; called on every turn of its loop."""

    def __init__(self, control: RecorderControl, state: RecorderState, deadline: float | None) -> None:
        self._control = control
        self._state = state
        self._deadline = deadline
        self._last_beat: float | None = None

    def should_stop(self, now: float) -> bool:
        if self._last_beat is None or now - self._last_beat >= HEARTBEAT_SECONDS:
            self._state = RecorderState(pid=self._state.pid, session=self._state.session, heartbeat=now)
            self._control.beat(self._state)
            self._last_beat = now
        deadline_reached = self._deadline is not None and now >= self._deadline
        return deadline_reached or self._control.stop_requested()
