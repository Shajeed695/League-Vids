"""Completeness checks for disposable video proxies and speech audio."""

import math
import subprocess
import wave
from fractions import Fraction

import cv2
from hud_geometry import STANDARD
from mix import AUDIO_TOLERANCE
from pipeline import read

VOICE_RATE = 16000


def stream_duration(stream):
    """Prefer the stream's own duration over container-wide duration."""
    for duration in (
        lambda: float(stream["duration"]),
        lambda: float(int(stream["duration_ts"]) * Fraction(stream["time_base"])),
        lambda: float(int(stream["nb_frames"]) / Fraction(stream["r_frame_rate"])),
    ):
        try:
            value = duration()
        except (KeyError, ValueError, TypeError, ZeroDivisionError, OverflowError):
            continue
        if math.isfinite(value) and value > 0:
            return value
    raise ValueError("Cannot establish source stream duration")


def source_durations(streams, track):
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    audio = [s for s in streams if s["codec_type"] == "audio"]
    if video is None or type(track) is not int or not 1 <= track <= len(audio):
        raise ValueError("Cannot identify source video and selected speech track")
    return stream_duration(video), stream_duration(audio[track - 1])


def expected_frames(duration):
    # The fps filter rounds the end timestamp to the nearest sample, half up.
    count = math.floor(duration * STANDARD.sample_rate + 0.5)
    if count < 1:
        raise ValueError("Recording is too short for the analysis sampling rate")
    return count


def validate_video(path, size, count, *, deep):
    """Check proxy metadata and decode all frames on a newly prepared stage.

    The warm check uses the previously verified file stamps and decodes the
    first and last sample. It does not certify every byte on every reuse.
    """
    from render import probe

    try:
        streams = probe(path)
        if len(streams) != 1 or streams[0]["codec_type"] != "video":
            raise ValueError("expected one video stream")
        video = streams[0]
        if (video["width"], video["height"]) != size:
            raise ValueError(f"expected {size[0]}x{size[1]} frames")
        if Fraction(video["r_frame_rate"]) != STANDARD.sample_rate:
            raise ValueError(f"expected {STANDARD.sample_rate} fps")
        if video.get("start_time", "0") != "N/A" and float(
            video.get("start_time", 0)
        ) != 0:
            raise ValueError("expected the first sample at source time zero")
        if deep:
            result = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-count_frames",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=nb_read_frames",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    str(path),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            if result.stderr.strip():
                raise ValueError(f"decode reported errors: {result.stderr.strip()}")
            actual = int(result.stdout.strip())
        else:
            cap = cv2.VideoCapture(str(path))
            try:
                if not cap.isOpened():
                    raise ValueError("cannot open video")
                actual = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                if actual != count:
                    raise ValueError(f"expected {count} frames, found {actual}")
                ok, first = cap.read()
                if not ok or first.shape[1::-1] != size:
                    raise ValueError("cannot decode first frame")
                if not cap.set(cv2.CAP_PROP_POS_FRAMES, count - 1):
                    raise ValueError("cannot seek to final frame")
                ok, last = cap.read()
                if not ok or last.shape[1::-1] != size:
                    raise ValueError("cannot decode final frame")
            finally:
                cap.release()
        if actual != count:
            raise ValueError(f"expected {count} frames, found {actual}")
    except (
        OSError,
        subprocess.CalledProcessError,
        ValueError,
        KeyError,
        ZeroDivisionError,
        cv2.error,
    ) as exc:
        raise ValueError(f"Incomplete or invalid {path.name}: {exc}") from exc


def validate_voice(path, video_duration, audio_duration):
    """Validate the declared PCM sample count and its actual extent on disk."""
    try:
        with wave.open(str(path), "rb") as audio:
            if (
                audio.getnchannels() != 1
                or audio.getsampwidth() != 2
                or audio.getframerate() != VOICE_RATE
                or audio.getcomptype() != "NONE"
            ):
                raise ValueError("expected mono 16-bit PCM at 16000 Hz")
            count = audio.getnframes()
            duration = count / VOICE_RATE
            if (
                count <= 0
                or duration + AUDIO_TOLERANCE < video_duration
                or abs(duration - audio_duration) > AUDIO_TOLERANCE
            ):
                raise ValueError(
                    f"found {duration:.3f}s of audio, expected "
                    f"{audio_duration:.3f}s (video {video_duration:.3f}s)"
                )
            # A truncated RIFF file can still declare the original sample count.
            tail = min(VOICE_RATE, count)
            audio.setpos(count - tail)
            if len(audio.readframes(tail)) != tail * 2:
                raise ValueError("PCM data ends before its declared sample count")
    except (OSError, EOFError, wave.Error, ValueError) as exc:
        raise ValueError(f"Incomplete or invalid {path.name}: {exc}") from exc


def audio_window(audio, last):
    """A short final window is valid. Missing data inside a window is not."""
    size = VOICE_RATE // STANDARD.sample_rate
    count = min(size, audio.getnframes() - audio.tell())
    if count <= 0 or (count != size and not last):
        raise ValueError("voice.wav ended before its expected analysis window")
    data = audio.readframes(count)
    if len(data) != count * 2:
        raise ValueError("voice.wav ended inside an expected analysis window")
    return data


def validate_prepared_audio(out, video_duration, audio_duration, track):
    try:
        recorded_track = read(out / "speech_track.json")
        if type(recorded_track) is not int or recorded_track != track:
            raise ValueError("speech_track.json differs from the selected audio track")
    except (OSError, ValueError) as exc:
        raise ValueError(f"Invalid prepared analysis markers: {exc}") from exc
    validate_voice(out / "voice.wav", video_duration, audio_duration)


def validate_prepared_video(out, video_duration, *, deep=True):
    count = expected_frames(video_duration)
    try:
        if read(out / "hud-filter.json") != STANDARD.filter:
            raise ValueError("hud-filter.json differs from the current HUD profile")
    except (OSError, ValueError) as exc:
        raise ValueError(f"Invalid prepared analysis markers: {exc}") from exc
    for name, size in (
        ("scan.avi", STANDARD.overview_size),
        ("field.avi", STANDARD.field_size),
        ("hud.mkv", STANDARD.proxy_size),
    ):
        validate_video(out / name, size, count, deep=deep)


def validate_prepared(out, streams, track, *, deep=True):
    video_duration, audio_duration = source_durations(streams, track)
    validate_prepared_audio(out, video_duration, audio_duration, track)
    validate_prepared_video(out, video_duration, deep=deep)
