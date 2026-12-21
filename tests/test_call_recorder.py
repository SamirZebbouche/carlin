"""The call recorder: two synchronised tracks at Moshi's rate, outside any working copy."""

import json
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest
from fake_call_audio import babble, dominant_frequency, energy_at, read_wav, tone, two_tones, write_wav
from numpy.typing import NDArray

from call_recorder import cli
from call_recorder.alignment import Placement, TrackAligner
from call_recorder.control import (
    HEARTBEAT_SECONDS,
    STALE_AFTER_SECONDS,
    Heartbeat,
    RecorderControl,
    RecorderState,
)
from call_recorder.folder import (
    CALL_RECORDINGS,
    LIFE_FOLDER_VARIABLE,
    RecordingsInRepositoryError,
    recordings_folder,
)
from call_recorder.pcm import MOSHI_RATE, Resampler, to_mono, to_pcm16
from call_recorder.recording import (
    ASSISTANT,
    PILOT,
    SESSION_FILE,
    CallAudio,
    CallAudioError,
    new_session_folder,
    record,
)
from call_recorder.separation import LEAK_LIMIT, measure

STARTED_AT = datetime(2026, 12, 19, 14, 3, 22).astimezone()


def stepping_clock(*moments: float) -> Callable[[], float]:
    """A clock that gives ``moments`` in turn, then stays on the last one."""
    values: Iterator[float] = iter(moments)
    last = [moments[0]]

    def now() -> float:
        last[0] = next(values, last[0])
        return last[0]

    return now


# Alignment ------------------------------------------------------------------------------------------------


def test_chunks_arriving_on_time_are_written_as_they_are() -> None:
    aligner = TrackAligner(rate=1000, start=10.0)
    assert aligner.place(chunk_end=10.02, length=20) == Placement(silence=0, skip=0)
    assert aligner.place(chunk_end=10.04, length=20) == Placement(silence=0, skip=0)
    assert aligner.written == 40


def test_a_track_that_fell_silent_is_filled_with_silence_up_to_the_shared_clock() -> None:
    aligner = TrackAligner(rate=1000, start=0.0)
    aligner.place(chunk_end=0.02, length=20)
    assert aligner.place(chunk_end=1.02, length=20) == Placement(silence=980, skip=0)
    assert aligner.written == 1020
    assert aligner.silence_added == 980


def test_a_track_that_runs_ahead_drops_its_oldest_samples() -> None:
    aligner = TrackAligner(rate=1000, start=0.0)
    aligner.place(chunk_end=0.5, length=500)
    assert aligner.place(chunk_end=0.52, length=120) == Placement(silence=0, skip=100)
    assert aligner.written == 520
    assert aligner.samples_dropped == 100


def test_jitter_within_the_tolerance_is_left_alone() -> None:
    aligner = TrackAligner(rate=1000, start=0.0, tolerance=0.05)
    aligner.place(chunk_end=0.02, length=20)
    assert aligner.place(chunk_end=0.09, length=20) == Placement(silence=0, skip=0)
    assert aligner.place(chunk_end=0.06, length=20) == Placement(silence=0, skip=0)


def test_a_track_is_padded_to_a_length_but_never_cut() -> None:
    aligner = TrackAligner(rate=1000, start=0.0)
    aligner.place(chunk_end=0.1, length=100)
    assert aligner.pad_to(250) == 150
    assert aligner.pad_to(200) == 0
    assert aligner.written == 250


# Signal ---------------------------------------------------------------------------------------------------


def test_a_device_s_channels_are_averaged_into_one() -> None:
    stereo = np.array([[16384, 0], [-16384, -16384]], dtype="<i2").tobytes()
    assert to_mono(stereo, channels=2).tolist() == [0.25, -0.5]


def test_samples_beyond_full_scale_are_clipped_not_wrapped() -> None:
    pcm = np.frombuffer(to_pcm16(np.array([2.0, -2.0, 0.5], dtype=np.float32)), dtype="<i2")
    assert pcm.tolist() == [32767, -32768, 16384]


@pytest.mark.parametrize("input_rate", [48_000, 44_100, 24_000])
def test_a_track_is_resampled_to_moshi_s_rate_keeping_its_pitch(input_rate: int) -> None:
    resampler = Resampler(input_rate)
    source = to_mono(tone(1000.0, input_rate, 1, 0.0, 1.0), channels=1)
    output = np.concatenate(
        [resampler.process(part) for part in np.array_split(source, 50)] + [resampler.flush()]
    )
    assert len(output) == pytest.approx(MOSHI_RATE, abs=MOSHI_RATE * 0.01)
    assert dominant_frequency(output.astype(np.float64), MOSHI_RATE) == pytest.approx(1000.0, abs=2)


def test_the_resampler_s_delay_is_known_and_given_back_at_the_end() -> None:
    resampler = Resampler(44_100)
    output = resampler.process(to_mono(tone(1000.0, 44_100, 1, 0.0, 0.1), channels=1))
    assert resampler.pending == pytest.approx(2400 - len(output))
    assert len(resampler.flush()) == pytest.approx(resampler.pending, abs=2)


# A recording ----------------------------------------------------------------------------------------------


def test_a_recording_writes_two_mono_tracks_at_24_khz_with_the_same_length(tmp_path: Path) -> None:
    audio = two_tones(stepping_clock(100.0, 103.0), seconds=3.0, assistant_gap=(1.0, 2.0))

    summary = record(audio, tmp_path / "call", stepping_clock(100.0, 103.0), STARTED_AT, lambda: True)

    pilot_params, pilot = read_wav(tmp_path / "call" / "pilot.wav")
    assistant_params, assistant = read_wav(tmp_path / "call" / "assistant.wav")
    for params in (pilot_params, assistant_params):
        assert (params.nchannels, params.sampwidth, params.framerate) == (1, 2, MOSHI_RATE)
    assert len(pilot) == len(assistant) == pytest.approx(3 * MOSHI_RATE, abs=MOSHI_RATE * 0.01)
    assert summary.duration_seconds == pytest.approx(3.0, abs=0.03)
    assert audio.closed


def test_each_track_holds_only_its_own_device(tmp_path: Path) -> None:
    audio = two_tones(stepping_clock(0.0, 3.0), seconds=3.0, assistant_gap=(1.0, 2.0))

    record(audio, tmp_path / "call", stepping_clock(0.0, 3.0), STARTED_AT, lambda: True)

    _, pilot = read_wav(tmp_path / "call" / "pilot.wav")
    _, assistant = read_wav(tmp_path / "call" / "assistant.wav")
    assert energy_at(pilot, MOSHI_RATE, 440.0) > 0.99
    assert energy_at(pilot, MOSHI_RATE, 1000.0) < 0.001
    assert energy_at(assistant, MOSHI_RATE, 1000.0) > 0.99
    assert energy_at(assistant, MOSHI_RATE, 440.0) < 0.001


def test_a_silent_loopback_stays_in_step_with_the_microphone(tmp_path: Path) -> None:
    audio = two_tones(stepping_clock(0.0, 3.0), seconds=3.0, assistant_gap=(1.0, 2.0))

    record(audio, tmp_path / "call", stepping_clock(0.0, 3.0), STARTED_AT, lambda: True)

    _, assistant = read_wav(tmp_path / "call" / "assistant.wav")
    margin = round(0.05 * MOSHI_RATE)
    gap = assistant[MOSHI_RATE + margin : 2 * MOSHI_RATE - margin]
    after_gap = assistant[2 * MOSHI_RATE + margin : 3 * MOSHI_RATE - margin]
    assert np.abs(gap).max() == 0.0
    assert np.abs(after_gap).max() > 0.4


def test_a_recording_describes_itself_in_its_session_file(tmp_path: Path) -> None:
    audio = two_tones(stepping_clock(0.0, 3.0), seconds=3.0, assistant_gap=(1.0, 2.0))

    record(audio, tmp_path / "call", stepping_clock(0.0, 3.0), STARTED_AT, lambda: True)

    session = json.loads((tmp_path / "call" / SESSION_FILE).read_text(encoding="utf-8"))
    assert session["sample_rate"] == MOSHI_RATE
    assert session["started_at"] == STARTED_AT.isoformat(timespec="seconds")
    assert session["tracks"][PILOT]["file"] == "pilot.wav"
    assert session["tracks"][PILOT]["device"] == "fake microphone"
    assert session["tracks"][ASSISTANT]["device_rate"] == 44_100
    assert session["tracks"][ASSISTANT]["silence_added_seconds"] == pytest.approx(1.0, abs=0.03)


def test_ctrl_c_still_leaves_two_playable_tracks(tmp_path: Path) -> None:
    audio = two_tones(stepping_clock(0.0, 3.0), seconds=3.0, assistant_gap=(1.0, 2.0))

    def interrupted() -> bool:
        raise KeyboardInterrupt

    summary = record(audio, tmp_path / "call", stepping_clock(0.0, 3.0), STARTED_AT, interrupted)

    assert summary.duration_seconds == pytest.approx(3.0, abs=0.03)
    assert (
        read_wav(tmp_path / "call" / "pilot.wav")[0].nframes
        == read_wav(tmp_path / "call" / "assistant.wav")[0].nframes
    )


def test_a_new_session_never_reuses_a_folder(tmp_path: Path) -> None:
    first = new_session_folder(tmp_path, STARTED_AT)
    first.mkdir()
    second = new_session_folder(tmp_path, STARTED_AT)
    assert first.name == "2026-12-19_14-03-22"
    assert second.name == "2026-12-19_14-03-22_2"


# Folder ---------------------------------------------------------------------------------------------------


def test_recordings_go_to_the_life_folder_named_by_the_environment(tmp_path: Path) -> None:
    folder = recordings_folder({LIFE_FOLDER_VARIABLE: str(tmp_path / "life")})
    assert folder == (tmp_path / "life" / CALL_RECORDINGS).resolve()


def test_without_a_life_folder_recordings_go_under_the_home_folder() -> None:
    folder = recordings_folder({})
    assert folder == (Path.home() / "Carlin" / "life" / CALL_RECORDINGS).resolve()


def test_recordings_inside_a_working_copy_are_refused(tmp_path: Path) -> None:
    (tmp_path / "repository" / ".git").mkdir(parents=True)
    with pytest.raises(RecordingsInRepositoryError):
        recordings_folder({}, tmp_path / "repository" / "recordings")


# Starting and stopping ------------------------------------------------------------------------------------


def test_a_recorder_is_running_only_while_its_heartbeat_is_fresh(tmp_path: Path) -> None:
    control = RecorderControl(tmp_path)
    assert control.running(now=1000.0) is None
    control.beat(RecorderState(pid=42, session="call", heartbeat=1000.0))
    assert control.running(now=1000.0 + STALE_AFTER_SECONDS) == RecorderState(42, "call", 1000.0)
    assert control.running(now=1000.1 + STALE_AFTER_SECONDS) is None


def test_an_unreadable_state_means_no_recorder(tmp_path: Path) -> None:
    (tmp_path / "recorder.json").write_text("{not json", encoding="utf-8")
    assert RecorderControl(tmp_path).running(now=0.0) is None


def test_a_stop_request_is_seen_then_cleared(tmp_path: Path) -> None:
    control = RecorderControl(tmp_path)
    assert not control.stop_requested()
    control.request_stop()
    assert control.stop_requested()
    control.clear()
    assert not control.stop_requested()


def test_the_heartbeat_beats_every_second_and_stops_at_the_deadline(tmp_path: Path) -> None:
    control = RecorderControl(tmp_path)
    heartbeat = Heartbeat(control, RecorderState(7, "call", 0.0), deadline=10.0)

    assert not heartbeat.should_stop(now=5.0)
    assert control.running(now=5.0) == RecorderState(7, "call", 5.0)
    assert not heartbeat.should_stop(now=5.0 + HEARTBEAT_SECONDS / 2)
    assert control.running(now=5.0) == RecorderState(7, "call", 5.0)
    assert not heartbeat.should_stop(now=5.0 + HEARTBEAT_SECONDS)
    assert control.running(now=6.0) == RecorderState(7, "call", 5.0 + HEARTBEAT_SECONDS)
    assert heartbeat.should_stop(now=10.0)


def test_the_heartbeat_stops_on_request(tmp_path: Path) -> None:
    control = RecorderControl(tmp_path)
    heartbeat = Heartbeat(control, RecorderState(7, "call", 0.0), deadline=None)
    assert not heartbeat.should_stop(now=1.0)
    control.request_stop()
    assert heartbeat.should_stop(now=1.1)


# Command line ---------------------------------------------------------------------------------------------


def fake_audio() -> CallAudio:
    return two_tones(time.monotonic, seconds=0.2, assistant_gap=(0.1, 0.1))


def test_start_records_for_the_given_duration(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = cli.main(
        ["--folder", str(tmp_path), "start", "--duration", "0"], {}, audio_factory=fake_audio
    )

    assert exit_code == cli.EXIT_OK
    (session,) = [path for path in tmp_path.iterdir() if path.is_dir()]
    assert {path.name for path in session.iterdir()} == {"pilot.wav", "assistant.wav", SESSION_FILE}
    assert not (tmp_path / "recorder.json").exists()
    assert "Saved" in capsys.readouterr().out


def test_start_refuses_while_another_recorder_runs(tmp_path: Path) -> None:
    RecorderControl(tmp_path).beat(RecorderState(pid=1, session="call", heartbeat=time.time()))

    exit_code = cli.main(["--folder", str(tmp_path), "start"], {}, audio_factory=fake_audio)

    assert exit_code == cli.EXIT_REFUSED


def test_toggle_starts_a_recorder_in_the_background_when_none_runs(tmp_path: Path) -> None:
    spawned: list[tuple[Sequence[str], Path]] = []

    exit_code = cli.main(
        ["toggle", "--folder", str(tmp_path)],
        {},
        spawn=lambda command, output: spawned.append((command, output)),
        script="record_call.py",
    )

    assert exit_code == cli.EXIT_OK
    root = tmp_path.resolve()
    assert spawned == [
        ([sys.executable, "record_call.py", "start", "--folder", str(root)], root / cli.BACKGROUND_OUTPUT)
    ]


def test_toggle_stops_the_running_recorder(tmp_path: Path) -> None:
    control = RecorderControl(tmp_path)
    control.beat(RecorderState(pid=1, session="call", heartbeat=time.time()))
    spawned: list[tuple[Sequence[str], Path]] = []

    cli.main(
        ["toggle", "--folder", str(tmp_path)],
        {},
        spawn=lambda command, output: spawned.append((command, output)),
    )

    assert control.stop_requested()
    assert spawned == []


class UnpluggedAudio:
    """A call whose devices cannot be opened."""

    formats = two_tones(time.monotonic, seconds=0.1, assistant_gap=(0.0, 0.0)).formats

    def open(self, chunks: object) -> None:
        raise CallAudioError("no microphone")

    def close(self) -> None:
        pass


def test_devices_that_cannot_be_opened_are_refused_and_leave_no_recording(tmp_path: Path) -> None:
    exit_code = cli.main(["--folder", str(tmp_path), "start"], {}, audio_factory=UnpluggedAudio)

    assert exit_code == cli.EXIT_REFUSED
    assert [path for path in tmp_path.iterdir() if path.is_dir()] == []
    assert not (tmp_path / "recorder.json").exists()


def test_a_folder_inside_a_working_copy_is_refused_before_anything_records(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()

    exit_code = cli.main(["--folder", str(tmp_path / "calls"), "start"], {}, audio_factory=fake_audio)

    assert exit_code == cli.EXIT_REFUSED
    assert not (tmp_path / "calls").exists()


# Separation -----------------------------------------------------------------------------------------------

RATE = 24_000


def delayed(samples: NDArray[np.float64], seconds: float) -> NDArray[np.float64]:
    shift = round(seconds * RATE)
    return np.concatenate([np.zeros(shift), samples[:-shift]])


def test_a_microphone_that_hears_the_loudspeakers_leaks() -> None:
    assistant = babble(10.0, RATE, seed=1)
    pilot = 0.5 * delayed(assistant, 0.15) + 0.001 * np.random.default_rng(3).standard_normal(len(assistant))

    result = measure(pilot, assistant, RATE)

    assert result.leak is not None
    assert result.leak > 0.9
    assert result.delay_seconds == pytest.approx(0.15, abs=0.01)
    assert result.separated is False


def test_a_microphone_that_hears_only_the_pilot_is_separated() -> None:
    assistant = babble(10.0, RATE, seed=1)
    pilot = babble(10.0, RATE, seed=2)

    result = measure(pilot, assistant, RATE)

    assert result.leak is not None
    assert result.leak < LEAK_LIMIT
    assert result.separated is True


def test_a_silent_assistant_leaves_nothing_to_measure() -> None:
    result = measure(babble(10.0, RATE, seed=2), np.zeros(10 * RATE), RATE)

    assert result.leak is None
    assert result.separated is None
    assert result.assistant_dbfs == -120.0


def make_session(folder: Path, pilot: NDArray[np.float64], assistant: NDArray[np.float64]) -> Path:
    folder.mkdir(parents=True)
    write_wav(folder / "pilot.wav", pilot, RATE)
    write_wav(folder / "assistant.wav", assistant, RATE)
    return folder


def test_check_passes_the_latest_session_when_its_tracks_are_separate(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assistant = babble(5.0, RATE, seed=1)
    make_session(tmp_path / "2026-12-19_10-00-00", 0.5 * delayed(assistant, 0.1), assistant)
    make_session(tmp_path / "2026-12-19_11-00-00", babble(5.0, RATE, seed=2), assistant)

    exit_code = cli.main(["--folder", str(tmp_path), "check"], {})

    assert exit_code == cli.EXIT_OK
    output = capsys.readouterr().out
    assert "2026-12-19_11-00-00" in output
    assert "Separated" in output


def test_check_fails_a_session_whose_microphone_hears_the_assistant(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assistant = babble(5.0, RATE, seed=1)
    session = make_session(tmp_path / "call", 0.5 * delayed(assistant, 0.1), assistant)

    exit_code = cli.main(["--folder", str(tmp_path), "check", str(session)], {})

    assert exit_code == cli.EXIT_NOT_SEPARATED
    assert "Not separated" in capsys.readouterr().out


def test_check_without_any_recording_says_so(tmp_path: Path) -> None:
    assert cli.main(["--folder", str(tmp_path / "none"), "check"], {}) == cli.EXIT_NOT_SEPARATED
