"""Turn device audio into Moshi's format: mono, 24 kHz, 16-bit PCM."""

import numpy as np
import soxr
from numpy.typing import NDArray

MOSHI_RATE = 24_000
PCM16_FULL_SCALE = 32_768
PCM16_MAX = 32_767

Samples = NDArray[np.float32]


def to_mono(data: bytes, channels: int) -> Samples:
    """Interleaved 16-bit PCM from a device, averaged over its channels, as floats in [-1, 1)."""
    frames = np.frombuffer(data, dtype="<i2").reshape(-1, channels)
    return (frames.astype(np.float32).mean(axis=1) / PCM16_FULL_SCALE).astype(np.float32)


def to_pcm16(samples: Samples) -> bytes:
    """Floats in [-1, 1] as little-endian 16-bit PCM, clipped rather than wrapped."""
    scaled = np.clip(np.round(samples * PCM16_FULL_SCALE), -PCM16_FULL_SCALE, PCM16_MAX)
    return scaled.astype("<i2").tobytes()


class Resampler:
    """Streams one track from its device rate to the output rate."""

    def __init__(self, input_rate: int, output_rate: int = MOSHI_RATE) -> None:
        self._ratio = output_rate / input_rate
        self._passthrough = input_rate == output_rate
        self._stream = soxr.ResampleStream(input_rate, output_rate, 1, dtype="float32", quality="HQ")
        self._taken = 0
        self._given = 0

    @property
    def pending(self) -> float:
        """How many output samples the resampler still holds back: its delay, in output samples."""
        return self._taken * self._ratio - self._given

    def process(self, samples: Samples) -> Samples:
        if self._passthrough:
            return samples
        output = np.asarray(self._stream.resample_chunk(samples), dtype=np.float32)
        self._taken += len(samples)
        self._given += len(output)
        return output

    def flush(self) -> Samples:
        """The samples still held by the resampler, at the end of the track."""
        if self._passthrough:
            return np.zeros(0, dtype=np.float32)
        return np.asarray(self._stream.resample_chunk(np.zeros(0, dtype=np.float32), last=True), np.float32)
