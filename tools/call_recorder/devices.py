"""The call's two devices on Windows, through WASAPI: the default microphone, and the default output.

Windows only. The microphone is read through PortAudio (``sounddevice``), which opens any WASAPI capture
device. The output is captured in loopback through ``soundcard``, as PortAudio cannot open a loopback; while
the output plays nothing, ``soundcard`` returns silence for the time that passed, and the aligner fills any
gap that remains.
"""

import queue
import threading
import time
from collections.abc import Callable, Mapping
from typing import Any

import numpy as np
import soundcard
import sounddevice

from call_recorder.pcm import to_pcm16
from call_recorder.recording import ASSISTANT, PILOT, CallAudioError, Chunk, SourceFormat

DEVICE_RATE = 48_000
"""The usual WASAPI mix rate; Windows converts if a device runs at another one."""
MAX_CHANNELS = 2
BLOCK_FRAMES = 960
"""20 ms at 48 kHz."""
JOIN_SECONDS = 2.0
OPEN_SECONDS = 10.0


class WasapiCallAudio:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._stop = threading.Event()
        self._loopback_thread: threading.Thread | None = None
        self._microphone_stream: Any = None
        try:
            wasapi = next(api for api in sounddevice.query_hostapis() if "WASAPI" in api["name"])
            self._microphone = sounddevice.query_devices(wasapi["default_input_device"])
            output = soundcard.default_speaker()
            self._loopback = soundcard.get_microphone(output.id, include_loopback=True)
        except (StopIteration, sounddevice.PortAudioError, RuntimeError, IndexError, ValueError) as error:
            raise CallAudioError(f"cannot find the call's devices: {error}") from error
        self._microphone_channels = min(MAX_CHANNELS, int(self._microphone["max_input_channels"]))
        self._formats = {
            PILOT: SourceFormat(str(self._microphone["name"]), DEVICE_RATE, self._microphone_channels),
            ASSISTANT: SourceFormat(f"{output.name} (loopback)", DEVICE_RATE, MAX_CHANNELS),
        }

    @property
    def formats(self) -> Mapping[str, SourceFormat]:
        return self._formats

    def open(self, chunks: "queue.Queue[Chunk]") -> None:
        self._stop.clear()
        loopback_open = threading.Event()
        self._loopback_thread = threading.Thread(
            target=self._capture_loopback, args=(chunks, loopback_open), name="capture-loopback", daemon=True
        )
        self._loopback_thread.start()
        if not loopback_open.wait(OPEN_SECONDS) or self._stop.is_set():
            self.close()
            raise CallAudioError("cannot open the output in loopback")
        try:
            self._microphone_stream = sounddevice.InputStream(
                device=self._microphone["index"],
                samplerate=DEVICE_RATE,
                channels=self._microphone_channels,
                dtype="int16",
                blocksize=BLOCK_FRAMES,
                callback=self._on_microphone(chunks),
                extra_settings=sounddevice.WasapiSettings(auto_convert=True),
            )
            self._microphone_stream.start()
        except sounddevice.PortAudioError as error:
            self.close()
            raise CallAudioError(f"cannot open the microphone: {error}") from error

    def close(self) -> None:
        self._stop.set()
        if self._microphone_stream is not None:
            self._microphone_stream.stop()
            self._microphone_stream.close()
            self._microphone_stream = None
        if self._loopback_thread is not None:
            self._loopback_thread.join(JOIN_SECONDS)
            self._loopback_thread = None

    def _on_microphone(self, chunks: "queue.Queue[Chunk]") -> Callable[[Any, int, Any, Any], None]:
        def on_audio(data: Any, frames: int, times: Any, status: Any) -> None:
            chunks.put(Chunk(track=PILOT, end=self._clock(), data=bytes(data)))

        return on_audio

    def _capture_loopback(self, chunks: "queue.Queue[Chunk]", opened: threading.Event) -> None:
        try:
            recording = self._loopback.recorder(
                samplerate=DEVICE_RATE, channels=MAX_CHANNELS, blocksize=BLOCK_FRAMES
            )
            recorder = recording.__enter__()
        except BaseException:
            self._stop.set()
            opened.set()
            raise
        opened.set()
        try:
            while not self._stop.is_set():
                frames = np.asarray(recorder.record(numframes=None), dtype=np.float32)
                if len(frames):
                    chunks.put(Chunk(track=ASSISTANT, end=self._clock(), data=to_pcm16(frames.reshape(-1))))
        finally:
            recording.__exit__(None, None, None)
