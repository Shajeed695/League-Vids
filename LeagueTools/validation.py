"""Validate the editor's inputs before analysis or timeline generation."""

import math
import re
import sys
from fractions import Fraction

from integrity import stream_duration
from items import DEFAULT_PATCH, load_catalog
from mix import AUDIO_TOLERANCE, gain
from pipeline import decisions, read

BOOLEANS = {
    "gameplay",
    "pacing",
    "routine_r",
    "second_pass",
    "trinkets",
    "verified_stems",
}
TIMES = {"game_zero", "wave_meet", "start", "end", "reaction_end"}
RANGES = {"keep", "skip", "cue_ranges"}
SETTINGS = (
    BOOLEANS
    | TIMES
    | RANGES
    | {
        "champion",
        "encoder",
        "flash_slot",
        "mix",
        "patch",
        "shop_db",
        "speech_track",
        "target",
        "vocabulary",
        "wave_ends",
    }
)
MIX_SETTINGS = {"mic_db", "game_db", "discord_db", "mute", "bridges"}


def warn(message):
    print(f"WARNING: {message}", file=sys.stderr, flush=True)


def unknown_keys(config, known, label):
    for key in sorted(config.keys() - known):
        warn(f"Unrecognised setting {label}.{key}; ignored")


def number(value, label):
    try:
        valid = type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError(f"{label} must be a finite number")
    return value


def array(value, label):
    if not isinstance(value, list):
        raise ValueError(f"{label} must be a JSON array")
    return value


def interval(row, duration, label, length=2):
    if not isinstance(row, list) or len(row) != length:
        raise ValueError(f"{label} must contain {length} source times")
    start, end = (number(v, label) for v in row[:2])
    if not 0 <= start < end <= duration:
        raise ValueError(f"{label} must be increasing and within 0–{duration:.3f}s")
    return start, end


def check_ranges(rows, duration, label):
    for i, row in enumerate(array(rows, label), 1):
        interval(row, duration, f"{label} row {i}")


def check_gain(value, label):
    try:
        gain(number(value, label))
    except ValueError as exc:
        raise ValueError(f"{label}: {exc}") from exc


def speech_track(cfg, streams):
    tracks = sum(s.get("codec_type") == "audio" for s in streams)
    track = cfg.get("speech_track", 2 if tracks in (3, 4) else 1)
    if type(track) is not int or not 1 <= track <= tracks:
        raise ValueError(
            f"settings.json speech_track must select an existing audio track; "
            f"recording contains {tracks}, requested {track!r}"
        )
    return track


def check_mix(cfg, duration, tracks):
    mix = cfg.get("mix")
    if mix is None:
        return
    if not isinstance(mix, dict):
        raise ValueError("settings.json mix must be an object or null")
    if not mix:
        return
    if tracks < 3:
        raise ValueError("settings.json mix needs mic on track 2 and game on track 3")
    unknown_keys(mix, MIX_SETTINGS, "settings.json mix")
    for key in ("mic_db", "game_db", "discord_db"):
        if key in mix:
            check_gain(mix[key], f"settings.json mix.{key}")
    if "discord_db" in mix and tracks < 4:
        warn("settings.json mix.discord_db has no track 4 to adjust")
    check_ranges(mix.get("mute", []), duration, "settings.json mix.mute")
    bridges = []
    for i, row in enumerate(array(mix.get("bridges", []), "mix.bridges"), 1):
        label = f"settings.json mix.bridges row {i}"
        start, end = interval(row, duration, label, length=3)
        source = number(row[2], label)
        if source < 0 or source + end - start > duration + 1e-6:
            raise ValueError(f"{label} replacement speech extends beyond recording")
        bridges.append((start, end))
    bridges.sort()
    if any(a < end for (_, end), (a, _) in zip(bridges, bridges[1:])):
        raise ValueError("settings.json mix.bridges contains overlapping destinations")


def check_settings(cfg, duration, streams):
    if not isinstance(cfg, dict):
        raise ValueError("settings.json must contain a JSON object")
    unknown_keys(cfg, SETTINGS, "settings.json")
    for key in sorted(BOOLEANS & cfg.keys()):
        if type(cfg[key]) is not bool:
            raise ValueError(f"settings.json {key} must be true or false")
    for key in sorted(TIMES & cfg.keys()):
        if cfg[key] is None:
            continue
        label = f"settings.json {key}"
        value = number(cfg[key], label)
        # With a late-start recording, game zero and the first wave can
        # precede the recording. All cut boundaries still use source time.
        if value > duration or (key not in {"game_zero", "wave_meet"} and value < 0):
            raise ValueError(f"{label} is outside recording duration")
    start, end = cfg.get("start"), cfg.get("end")
    if end is not None and (end <= 0 or (start is not None and end <= start)):
        raise ValueError("settings.json end must follow start")
    if start is not None and start >= duration:
        raise ValueError("settings.json start must precede recording end")
    if "target" in cfg and number(cfg["target"], "settings.json target") <= 0:
        raise ValueError("settings.json target must be positive")
    for key in sorted(RANGES & cfg.keys()):
        check_ranges(cfg[key], duration, f"settings.json {key}")
    for i, value in enumerate(array(cfg.get("wave_ends", []), "wave_ends"), 1):
        if (
            not 0
            <= number(value, f"wave_ends row {i}")
            <= (end if end is not None else duration)
        ):
            raise ValueError(
                f"settings.json wave_ends row {i} is outside recording or explicit gameplay end"
            )
    if cfg.get("champion") is not None and not isinstance(cfg["champion"], str):
        raise ValueError("settings.json champion must be text or null")
    if cfg.get("flash_slot", "D") not in (None, "D", "F"):
        raise ValueError("settings.json flash_slot must be D, F or null")
    if cfg.get("encoder", "auto") not in ("auto", "libx264", "h264_amf"):
        raise ValueError("settings.json encoder must be auto, libx264 or h264_amf")
    patch = cfg.get("patch", DEFAULT_PATCH)
    if not isinstance(patch, str) or not re.fullmatch(r"\d+\.\d+\.\d+", patch):
        raise ValueError("settings.json patch must be a Data Dragon patch version")
    if any(
        not isinstance(v, str) for v in array(cfg.get("vocabulary", []), "vocabulary")
    ):
        raise ValueError("settings.json vocabulary must contain text entries")
    check_gain(cfg.get("shop_db", 0), "settings.json shop_db")
    speech_track(cfg, streams)
    tracks = sum(s.get("codec_type") == "audio" for s in streams)
    check_mix(cfg, duration, tracks)
    if cfg.get("verified_stems") and tracks < 3:
        warn(
            "settings.json verified_stems is true but fewer than three audio tracks exist"
        )


def metadata_time(stream, name, label):
    try:
        value = stream_duration(stream) if name == "duration" else float(stream[name])
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{label} has no usable {name} metadata") from exc
    return number(value, f"{label} {name}")


def check_video(src, streams):
    try:
        if not src.is_file():
            raise ValueError(f"Recording is not a file: {src}")
        with src.open("rb") as f:
            if not f.read(1):
                raise ValueError(f"Recording is empty: {src}")
    except OSError as exc:
        raise ValueError(f"Cannot read recording {src}: {exc}") from exc
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video is None:
        raise ValueError("Recording contains no video stream")
    try:
        width, height = video["width"], video["height"]
        supported = (
            type(width) is int
            and type(height) is int
            and width > 0
            and height > 0
            and width * 9 == height * 16
            and Fraction(video["r_frame_rate"]) == 60
        )
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        supported = False
    if not supported:
        raise ValueError("This HUD profile needs a 16:9 60 fps recording")
    duration = metadata_time(video, "duration", "Video stream")
    if duration < 1 / 60:
        raise ValueError("Recording must contain at least one video frame")
    try:
        average = float(Fraction(video["avg_frame_rate"]))
    except (KeyError, ValueError, TypeError, ZeroDivisionError):
        average = None
    if average is not None and abs(average - 60) * duration > 1.01:
        raise ValueError("Recording average frame rate differs from 60 fps")
    start = metadata_time(video, "start_time", "Video stream")
    if abs(start) > AUDIO_TOLERANCE:
        raise ValueError("Video stream must start near recording time zero")
    return duration, start


def check_audio(cfg, streams, duration, video_start):
    audio = [s for s in streams if s.get("codec_type") == "audio"]
    required = {speech_track(cfg, streams)}
    if cfg.get("mix"):
        required.update(range(2, min(4, len(audio)) + 1))
    else:
        required.add(1)
    for track in sorted(required):
        label = f"Required audio track {track}"
        stream = audio[track - 1]
        start = metadata_time(stream, "start_time", label)
        length = metadata_time(stream, "duration", label)
        if length <= 0:
            raise ValueError(f"{label} is empty")
        if abs(start - video_start) > AUDIO_TOLERANCE:
            raise ValueError(f"{label} starts out of alignment with the video")
        if length < duration - AUDIO_TOLERANCE or (
            start + length < video_start + duration - AUDIO_TOLERANCE
        ):
            raise ValueError(f"{label} ends before the video; check the recording")
        if length > duration + AUDIO_TOLERANCE:
            warn(f"{label} is longer than video by {length - duration:.3f}s")


def check_models(root, cfg):
    models = root / "Models"
    names = ["tiny.en"]
    if cfg.get("second_pass", True):
        names.append("base.en")
    required = [
        models / name / leaf
        for name in names
        for leaf in ("config.json", "model.bin", "tokenizer.json", "vocabulary.txt")
    ]
    required.extend(
        models / "ocr" / leaf for leaf in ("craft_mlt_25k.pth", "english_g2.pth")
    )
    for path in required:
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError(
                f"Missing or empty model file {path}; see League Tools Guide.md"
            )


def preflight(src, out, streams, root):
    """Return the duration, effective settings, decisions and item catalogue."""
    duration, start = check_video(src, streams)
    try:
        cfg = read(out / "settings.json", {})
    except (OSError, ValueError) as exc:
        raise ValueError(f"Cannot read settings.json: {exc}") from exc
    check_settings(cfg, duration, streams)
    check_audio(cfg, streams, duration, start)
    try:
        cfg, choices = decisions(out, cfg, duration, create=False)
    except (OSError, ValueError) as exc:
        raise ValueError(f"Cannot use decisions.json: {exc}") from exc
    check_models(root, cfg)
    patch = cfg.get("patch", DEFAULT_PATCH)
    try:
        catalog = load_catalog(patch, root=root)
        if not catalog or any(not item["icon"].size for item in catalog.values()):
            raise ValueError("Item data or sprite images are incomplete")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f"Cannot use catalogue for patch {patch}: {exc}") from exc
    return duration, cfg, choices, catalog
