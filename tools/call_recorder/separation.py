"""How much of the assistant's track leaks into the pilot's: the check that the two tracks are separate.

The recorder never mixes the tracks, but a microphone near loudspeakers hears the assistant too, a little
later. While the assistant speaks, the loudness of the pilot's track then follows the assistant's. The leak is
the correlation of the two loudness envelopes over the moments the assistant speaks, at the delay where it is
highest: near 1 when the microphone hears the loudspeakers, near 0 when it hears only the pilot.
"""

import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

FRAME_SECONDS = 0.01
MAX_DELAY_SECONDS = 0.3
SPEAKING_DBFS = -50.0
MIN_SPEAKING_SECONDS = 1.0
LEAK_LIMIT = 0.5
SILENCE_DBFS = -120.0

Track = NDArray[np.float64]


@dataclass(frozen=True)
class Separation:
    pilot_dbfs: float
    assistant_dbfs: float
    leak: float | None
    """``None`` when the assistant spoke too little to measure anything."""
    delay_seconds: float

    @property
    def separated(self) -> bool | None:
        return None if self.leak is None else self.leak < LEAK_LIMIT


def read_track(path: Path) -> tuple[Track, int]:
    """A mono 16-bit WAV as floats in [-1, 1), with its rate."""
    with wave.open(str(path), "rb") as wav:
        params = wav.getparams()
        samples = np.frombuffer(wav.readframes(params.nframes), dtype="<i2").astype(np.float64) / 32768
    return samples, params.framerate


def loudness_dbfs(samples: Track) -> float:
    if not len(samples):
        return SILENCE_DBFS
    return _dbfs(float(np.sqrt(np.mean(samples**2))))


def measure(pilot: Track, assistant: Track, rate: int) -> Separation:
    hop = round(FRAME_SECONDS * rate)
    pilot_envelope, assistant_envelope = _envelope(pilot, hop), _envelope(assistant, hop)
    frames = min(len(pilot_envelope), len(assistant_envelope))
    max_delay = round(MAX_DELAY_SECONDS / FRAME_SECONDS)
    speaking = np.flatnonzero(assistant_envelope[: frames - max_delay] > SPEAKING_DBFS)
    best, best_delay = None, 0
    if len(speaking) * FRAME_SECONDS >= MIN_SPEAKING_SECONDS:
        for delay in range(max_delay + 1):
            correlation = _correlation(assistant_envelope[speaking], pilot_envelope[speaking + delay])
            if best is None or correlation > best:
                best, best_delay = correlation, delay
    return Separation(
        pilot_dbfs=loudness_dbfs(pilot),
        assistant_dbfs=loudness_dbfs(assistant),
        leak=best,
        delay_seconds=best_delay * FRAME_SECONDS,
    )


def _envelope(samples: Track, hop: int) -> Track:
    frames = len(samples) // hop
    power = np.mean(samples[: frames * hop].reshape(frames, hop) ** 2, axis=1)
    return np.asarray(10 * np.log10(np.maximum(power, 10 ** (SILENCE_DBFS / 10))), dtype=np.float64)


def _correlation(first: Track, second: Track) -> float:
    if np.std(first) == 0 or np.std(second) == 0:
        return 0.0
    return float(np.corrcoef(first, second)[0, 1])


def _dbfs(rms: float) -> float:
    return max(SILENCE_DBFS, 20 * float(np.log10(rms))) if rms > 0 else SILENCE_DBFS
