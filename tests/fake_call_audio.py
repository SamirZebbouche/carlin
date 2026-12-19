"""A fake call: two devices playing known tones, delivered as chunks with their arrival times."""

import queue
import wave
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from call_recorder.recording import ASSISTANT, PILOT, Chunk, SourceFormat

CHUNK_SECONDS = 0.02


def tone(frequency: float, rate: int, channels: int, start: float, seconds: float) -> bytes:
    """A sine at ``frequency``, as interleaved 16-bit PCM, its phase continuous from ``start``."""
    moments = start + np.arange(round(seconds * rate)) / rate
    mono = (0.5 * np.sin(2 * np.pi * frequency * moments) * 32767).astype("<i2")
    return np.repeat(mono[:, None], channels, axis=1).tobytes()


@dataclass(frozen=True)
class FakeTrack:
    source: SourceFormat
    frequency: float
    playing: Sequence[tuple[float, float]]
    """The spans, in seconds from the start, during which the device delivers audio."""


@dataclass
class FakeCallAudio:
    tracks: Mapping[str, FakeTrack]
    clock: Callable[[], float]
    closed: bool = False
    delivered: list[Chunk] = field(default_factory=list)

    @property
    def formats(self) -> Mapping[str, SourceFormat]:
        return {name: track.source for name, track in self.tracks.items()}

    def open(self, chunks: "queue.Queue[Chunk]") -> None:
        start = self.clock()
        for name, track in self.tracks.items():
            for begin, end in track.playing:
                moment = begin
                while moment < end - 1e-9:
                    data = tone(
                        track.frequency, track.source.rate, track.source.channels, moment, CHUNK_SECONDS
                    )
                    chunk = Chunk(track=name, end=start + moment + CHUNK_SECONDS, data=data)
                    chunks.put(chunk)
                    self.delivered.append(chunk)
                    moment += CHUNK_SECONDS

    def close(self) -> None:
        self.closed = True


def two_tones(
    clock: Callable[[], float], seconds: float, assistant_gap: tuple[float, float]
) -> FakeCallAudio:
    """The pilot at 440 Hz all along (48 kHz stereo); the assistant at 1 kHz (44.1 kHz stereo), but silent
    during ``assistant_gap``, as a loopback is while the PC plays nothing."""
    gap_start, gap_end = assistant_gap
    return FakeCallAudio(
        tracks={
            PILOT: FakeTrack(SourceFormat("fake microphone", 48_000, 2), 440.0, [(0.0, seconds)]),
            ASSISTANT: FakeTrack(
                SourceFormat("fake loopback", 44_100, 2), 1000.0, [(0.0, gap_start), (gap_end, seconds)]
            ),
        },
        clock=clock,
    )


def read_wav(path: Path) -> tuple[wave._wave_params, NDArray[np.float64]]:
    with wave.open(str(path), "rb") as wav:
        params = wav.getparams()
        samples = np.frombuffer(wav.readframes(params.nframes), dtype="<i2").astype(np.float64) / 32768
    return params, samples


def dominant_frequency(samples: NDArray[np.float64], rate: int) -> float:
    spectrum = np.abs(np.fft.rfft(samples))
    return float(np.fft.rfftfreq(len(samples), 1 / rate)[int(np.argmax(spectrum))])


def energy_at(samples: NDArray[np.float64], rate: int, frequency: float) -> float:
    """The share of the signal's energy within 20 Hz of ``frequency``."""
    spectrum = np.abs(np.fft.rfft(samples)) ** 2
    frequencies = np.fft.rfftfreq(len(samples), 1 / rate)
    total = float(spectrum.sum())
    return float(spectrum[np.abs(frequencies - frequency) <= 20].sum()) / total if total else 0.0


def babble(seconds: float, rate: int, seed: int) -> NDArray[np.float64]:
    """Speech-like noise: bursts of 100 ms, each on or off at random, like syllables and pauses."""
    generator = np.random.default_rng(seed)
    syllables = generator.random(round(seconds * 10)) < 0.6
    envelope = np.repeat(syllables.astype(np.float64), rate // 10)
    return 0.3 * envelope * generator.standard_normal(len(envelope))


def write_wav(path: Path, samples: NDArray[np.float64], rate: int) -> None:
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes((np.clip(samples, -1, 0.99997) * 32768).astype("<i2").tobytes())
