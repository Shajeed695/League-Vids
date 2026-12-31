"""Measure visual and audio signals independently at the overview sample rate."""

import json
import sys
import wave

import cv2
import numpy as np
from detectors import OVERVIEW
from hud_geometry import STANDARD
from integrity import audio_window, expected_frames, source_durations, validate_voice
from matches import edit_dir
from pipeline import code, detector_key, read, stage, version, write


def video_signals(path, count):
    from scenedetect import FrameTimecode
    from scenedetect.detectors import ContentDetector

    cap = cv2.VideoCapture(str(path))
    det = ContentDetector(
        threshold=OVERVIEW.scene_threshold, min_scene_len=OVERVIEW.min_scene_samples
    )
    rows = []
    prev = None
    try:
        for i in range(count):
            ok, f = cap.read()
            if not ok or f.shape[1::-1] != STANDARD.overview_size:
                raise ValueError(
                    f"scan.avi ended or has invalid frame size at sample {i}"
                )
            cut = det.process_frame(FrameTimecode(i, float(STANDARD.sample_rate)), f)
            crop = STANDARD.overview_motion.crop(f)
            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
            sat = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)[:, :, 1]
            motion = 0 if prev is None else cv2.absdiff(prev, gray).mean()
            prev = gray
            rows.append(
                [i, round(float(motion), 2), round(float(sat.mean()), 2), int(bool(cut))]
            )
        if cap.read()[0]:
            raise ValueError(f"scan.avi has extra frames beyond its expected {count}")
    finally:
        cap.release()
    return rows


def audio_signals(path, count):
    rows = []
    with wave.open(str(path), "rb") as audio:
        for i in range(count):
            samples = np.frombuffer(
                audio_window(audio, last=i == count - 1), dtype="<i2"
            ).astype(float)
            rms = np.sqrt(np.mean(samples**2))
            rows.append([i, round(float(rms), 2)])
    return rows


def validate_indexed_rows(rows, count, limits, label):
    if not isinstance(rows, list) or len(rows) != count:
        raise ValueError(f"{label} must contain {count} samples")
    for i, row in enumerate(rows):
        if (
            not isinstance(row, list)
            or len(row) != len(limits) + 1
            or type(row[0]) is not int
            or row[0] != i
        ):
            raise ValueError(f"{label} misaligned at sample {i}")
        if any(
            type(value) not in (int, float) or not 0 <= value <= limit
            for value, limit in zip(row[1:], limits)
        ):
            raise ValueError(f"{label} invalid value at sample {i}")


def validate_video_signals(rows, count):
    validate_indexed_rows(rows, count, (255, 255, 1), "signals-video.json")
    if any(type(row[3]) is not int for row in rows):
        raise ValueError("signals-video.json scene candidates must be 0 or 1")


def validate_audio_signals(rows, count):
    validate_indexed_rows(rows, count, (32768,), "signals-audio.json")


def assemble_signals(video_rows, audio_rows, count):
    """Keep the existing planner table, checking both sample indices and counts."""
    validate_video_signals(video_rows, count)
    validate_audio_signals(audio_rows, count)
    return [
        [motion, saturation, rms, cut]
        for (_, motion, saturation, cut), (_, rms) in zip(video_rows, audio_rows)
    ]


def scan_signals(out, video_duration, audio_duration):
    count = expected_frames(video_duration)
    visual = out / "signals-video.json"
    loudness = out / "signals-audio.json"
    combined = out / "signals.json"
    voice = out / "voice.wav"
    scan = out / "scan.avi"
    validate_voice(voice, video_duration, audio_duration)

    stage(
        out,
        "signals_video",
        [version(scan), count, code("scan"), detector_key(STANDARD, OVERVIEW)],
        [visual.name],
        lambda: write(visual, video_signals(scan, count)),
        validate=lambda deep: validate_video_signals(read(visual), count),
    )
    stage(
        out,
        "signals_audio",
        [
            version(voice),
            read(out / "speech_track.json"),
            count,
            STANDARD.sample_rate,
            code("scan"),
            code("integrity"),
        ],
        [loudness.name],
        lambda: write(loudness, audio_signals(voice, count)),
        validate=lambda deep: validate_audio_signals(read(loudness), count),
    )
    rows = assemble_signals(read(visual), read(loudness), count)

    def save():
        # Preserve the legacy table and its compact JSON serialization.
        pending = combined.with_suffix(".json.partial")
        pending.write_text(json.dumps(rows), encoding="utf8")
        pending.replace(combined)
        print(
            cv2.__version__,
            len(rows),
            "samples",
            sum(r[3] for r in rows),
            "scene candidates",
        )

    def validate(deep):
        if read(combined) != rows:
            raise ValueError("signals.json differs from the aligned signal samples")

    stage(
        out,
        "signals",
        [version(visual), version(loudness), count, code("scan")],
        [combined.name],
        save,
        validate=validate,
    )


if __name__ == "__main__":
    from render import probe

    out, _ = edit_dir(sys.argv[1])
    durations = source_durations(probe(sys.argv[1]), read(out / "speech_track.json"))
    scan_signals(out, *durations)
