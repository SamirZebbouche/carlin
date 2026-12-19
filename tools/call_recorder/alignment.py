"""Keep each track on the recording's shared clock, so the two tracks stay synchronised.

The microphone and the loopback are two devices with their own clocks, and the loopback delivers nothing
while the PC plays nothing. Each chunk is therefore placed by the time it arrived: when a track falls behind
the shared clock, silence fills the gap; when it runs ahead, the chunk's oldest samples are dropped. Small
jitter, within the tolerance, is left alone.
"""

from dataclasses import dataclass

DEFAULT_TOLERANCE_SECONDS = 0.05


@dataclass(frozen=True)
class Placement:
    """How to write one chunk: ``silence`` samples before it, and ``skip`` samples dropped from its start."""

    silence: int
    skip: int


class TrackAligner:
    """Places the chunks of one track on the shared clock, in samples at the track's output rate."""

    def __init__(self, rate: int, start: float, tolerance: float = DEFAULT_TOLERANCE_SECONDS) -> None:
        self._rate = rate
        self._start = start
        self._tolerance = round(tolerance * rate)
        self.written = 0
        self.silence_added = 0
        self.samples_dropped = 0

    def place(self, chunk_end: float, length: int) -> Placement:
        """Place a chunk of ``length`` samples whose last sample arrived at ``chunk_end``."""
        expected_start = round((chunk_end - self._start) * self._rate) - length
        gap = expected_start - self.written
        silence = gap if gap > self._tolerance else 0
        skip = min(-gap, length) if gap < -self._tolerance else 0
        self.written += silence + length - skip
        self.silence_added += silence
        self.samples_dropped += skip
        return Placement(silence=silence, skip=skip)

    def extend(self, length: int) -> None:
        """Count ``length`` samples written right after the previous ones, such as a resampler's tail."""
        self.written += length

    def samples_at(self, moment: float) -> int:
        """How many samples the track should hold at ``moment`` on the shared clock."""
        return max(0, round((moment - self._start) * self._rate))

    def pad_to(self, length: int) -> int:
        """The silence that brings the track to ``length`` samples; none if it already holds them."""
        missing = max(0, length - self.written)
        self.written += missing
        self.silence_added += missing
        return missing
