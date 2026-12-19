"""One call recording: two tracks written side by side, on one shared clock."""

import json
import queue
import wave
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol

from call_recorder.alignment import TrackAligner
from call_recorder.pcm import MOSHI_RATE, Resampler, Samples, to_mono, to_pcm16

PILOT = "pilot"
ASSISTANT = "assistant"
TRACKS = (PILOT, ASSISTANT)
"""The pilot's microphone, and the PC's output in loopback, where the assistant speaks."""

SESSION_FILE = "session.json"
SESSION_NAME_FORMAT = "%Y-%m-%d_%H-%M-%S"
SAMPLE_WIDTH_BYTES = 2
POLL_SECONDS = 0.1


@dataclass(frozen=True)
class SourceFormat:
    """What a device delivers: interleaved 16-bit PCM at ``rate`` with ``channels`` channels."""

    device: str
    rate: int
    channels: int


@dataclass(frozen=True)
class Chunk:
    """Audio from one track's device; ``end`` is when its last sample arrived, on the shared clock."""

    track: str
    end: float
    data: bytes


class CallAudioError(Exception):
    """The call's devices cannot be found or opened."""


class CallAudio(Protocol):
    """The two devices of a call; ``open`` starts putting their chunks on the queue, ``close`` stops it.

    Both raise ``CallAudioError`` when the devices cannot be found or opened."""

    @property
    def formats(self) -> Mapping[str, SourceFormat]: ...

    def open(self, chunks: "queue.Queue[Chunk]") -> None: ...

    def close(self) -> None: ...


@dataclass(frozen=True)
class TrackSummary:
    file: str
    device: str
    device_rate: int
    device_channels: int
    silence_added_seconds: float
    dropped_seconds: float


@dataclass(frozen=True)
class RecordingSummary:
    folder: Path
    started_at: str
    sample_rate: int
    duration_seconds: float
    tracks: Mapping[str, TrackSummary]


class _Track:
    def __init__(self, path: Path, source: SourceFormat, start: float) -> None:
        self.path = path
        self.source = source
        self.resampler = Resampler(source.rate, MOSHI_RATE)
        self.aligner = TrackAligner(MOSHI_RATE, start)
        self.wav = wave.open(str(path), "wb")  # noqa: SIM115 - closed by Recording.finish
        self.wav.setnchannels(1)
        self.wav.setsampwidth(SAMPLE_WIDTH_BYTES)
        self.wav.setframerate(MOSHI_RATE)

    def add(self, chunk: Chunk) -> None:
        samples = self.resampler.process(to_mono(chunk.data, self.source.channels))
        # The resampler holds back its last samples: what it gives back ends that much before the chunk.
        placement = self.aligner.place(chunk.end - self.resampler.pending / MOSHI_RATE, len(samples))
        self._write_silence(placement.silence)
        self._write(samples[placement.skip :])

    def flush(self) -> None:
        tail = self.resampler.flush()
        self.aligner.extend(len(tail))
        self._write(tail)

    def pad_to(self, length: int) -> None:
        self._write_silence(self.aligner.pad_to(length))

    def close(self) -> None:
        self.wav.close()

    def _write(self, samples: Samples) -> None:
        if len(samples):
            self.wav.writeframes(to_pcm16(samples))

    def _write_silence(self, length: int) -> None:
        if length:
            self.wav.writeframes(bytes(length * SAMPLE_WIDTH_BYTES))


class Recording:
    """Writes each track to its own mono WAV at Moshi's rate; both end with the same length."""

    def __init__(
        self, folder: Path, formats: Mapping[str, SourceFormat], start: float, started_at: datetime
    ) -> None:
        self.folder = folder
        self._started_at = started_at
        self._start = start
        folder.mkdir(parents=True, exist_ok=False)
        self._tracks = {name: _Track(folder / f"{name}.wav", formats[name], start) for name in TRACKS}

    def add(self, chunk: Chunk) -> None:
        self._tracks[chunk.track].add(chunk)

    def finish(self, end: float) -> RecordingSummary:
        """Flush, pad every track to the same length, close the files and write ``session.json``."""
        for track in self._tracks.values():
            track.flush()
        length = max(
            [track.aligner.samples_at(end) for track in self._tracks.values()]
            + [track.aligner.written for track in self._tracks.values()]
        )
        for track in self._tracks.values():
            track.pad_to(length)
            track.close()
        summary = RecordingSummary(
            folder=self.folder,
            started_at=self._started_at.isoformat(timespec="seconds"),
            sample_rate=MOSHI_RATE,
            duration_seconds=length / MOSHI_RATE,
            tracks={
                name: TrackSummary(
                    file=track.path.name,
                    device=track.source.device,
                    device_rate=track.source.rate,
                    device_channels=track.source.channels,
                    silence_added_seconds=track.aligner.silence_added / MOSHI_RATE,
                    dropped_seconds=track.aligner.samples_dropped / MOSHI_RATE,
                )
                for name, track in self._tracks.items()
            },
        )
        (self.folder / SESSION_FILE).write_text(_session_json(summary), encoding="utf-8")
        return summary


def _session_json(summary: RecordingSummary) -> str:
    return json.dumps(
        {
            "started_at": summary.started_at,
            "sample_rate": summary.sample_rate,
            "duration_seconds": round(summary.duration_seconds, 3),
            "tracks": {
                name: {
                    "file": track.file,
                    "device": track.device,
                    "device_rate": track.device_rate,
                    "device_channels": track.device_channels,
                    "silence_added_seconds": round(track.silence_added_seconds, 3),
                    "dropped_seconds": round(track.dropped_seconds, 3),
                }
                for name, track in summary.tracks.items()
            },
        },
        indent=2,
        ensure_ascii=False,
    )


def new_session_folder(root: Path, started_at: datetime) -> Path:
    """A fresh folder under ``root``, named after the start time; suffixed if that name is taken."""
    base = started_at.strftime(SESSION_NAME_FORMAT)
    candidate = root / base
    suffix = 2
    while candidate.exists():
        candidate = root / f"{base}_{suffix}"
        suffix += 1
    return candidate


def record(
    audio: CallAudio,
    folder: Path,
    clock: Callable[[], float],
    started_at: datetime,
    should_stop: Callable[[], bool],
) -> RecordingSummary:
    """Record ``audio`` into ``folder`` until ``should_stop`` says so, or the pilot presses Ctrl+C.

    ``clock`` is the monotonic clock the chunks' arrival times are measured on.
    """
    chunks: queue.Queue[Chunk] = queue.Queue()
    start = clock()
    audio.open(chunks)
    recording = Recording(folder, audio.formats, start, started_at)
    try:
        try:
            while not should_stop():
                try:
                    recording.add(chunks.get(timeout=POLL_SECONDS))
                except queue.Empty:
                    continue
        except KeyboardInterrupt:
            pass
    finally:
        # Even on a failure, the tracks are finished: what was recorded stays playable.
        audio.close()
        end = clock()
        while not chunks.empty():
            recording.add(chunks.get_nowait())
        summary = recording.finish(end)
    return summary
