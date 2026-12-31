import json
import subprocess as sp
import sys
from pathlib import Path

from detectors import CLOCK
from hud_geometry import STANDARD
from matches import edit_dir
from pipeline import code, read, stage, write

root = Path(__file__).resolve().parents[1]
models = root / "Models"


def save(out, name, data):
    (out / name).write_text(json.dumps(data, indent=1), encoding="utf8")


def prepare_media(src, out, digest, cfg):
    """Prepare independent video proxies and selected transcription audio."""
    from hud import FILTER
    from integrity import (
        source_durations,
        validate_prepared_audio,
        validate_prepared_video,
    )
    from render import probe
    from validation import speech_track

    key = {"match": out.name, "sha256": digest}
    meta = out / "source.json"
    if meta.exists() and read(meta) != key:
        raise ValueError(
            "Source changed. Rename the recording or archive the existing edit directory first."
        )
    write(meta, key)

    streams = probe(src)
    tracks = sum(s["codec_type"] == "audio" for s in streams)
    track = speech_track(cfg, streams)
    video_duration, audio_duration = source_durations(streams, track)
    print(
        f"Transcribing audio track {track} of {tracks}. Export uses track 1 unless a stem mix is configured.",
        flush=True,
    )

    # Share one decoder across the overview and lossless HUD crops.
    field_size = ":".join(map(str, STANDARD.field_size))
    overview_size = ":".join(map(str, STANDARD.overview_size))
    fps = STANDARD.sample_rate
    graph = (
        FILTER.replace(
            "[0:v]",
            "[0:v]split=3[full][overview][map];"
            f"[map]fps={fps},scale={field_size}[field];"
            f"[overview]fps={fps},scale={overview_size}[scan];[full]",
        )
        + "[hud]"
    )

    def prepare_video():
        sp.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-y",
                "-i",
                str(src),
                "-filter_complex",
                graph,
                "-map",
                "[scan]",
                "-c:v",
                "mjpeg",
                "-q:v",
                "4",
                str(out / "scan.avi"),
                "-map",
                "[field]",
                "-c:v",
                "mjpeg",
                "-q:v",
                "3",
                str(out / "field.avi"),
                "-map",
                "[hud]",
                "-c:v",
                "ffv1",
                "-level",
                "3",
                "-threads",
                "4",
                str(out / "hud.mkv"),
            ],
            check=True,
        )
        write(out / "hud-filter.json", FILTER)

    def prepare_audio():
        sp.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-y",
                "-i",
                str(src),
                "-map",
                f"0:a:{track - 1}",
                "-ac",
                "1",
                "-ar",
                "16000",
                str(out / "voice.wav"),
            ],
            check=True,
        )
        write(out / "speech_track.json", track)

    # Both stages must succeed, but their validity is independent. A legacy
    # combined "prepare" entry cannot establish either branch's validity.
    stage(
        out,
        "prepare_video",
        [digest, graph, code("analyze"), code("integrity")],
        [
            "scan.avi",
            "field.avi",
            "hud.mkv",
            "hud-filter.json",
        ],
        prepare_video,
        validate=lambda deep: validate_prepared_video(out, video_duration, deep=deep),
    )
    stage(
        out,
        "prepare_audio",
        [digest, track, code("analyze"), code("integrity")],
        ["voice.wav", "speech_track.json"],
        prepare_audio,
        validate=lambda deep: validate_prepared_audio(
            out, video_duration, audio_duration, track
        ),
    )
    return video_duration, audio_duration


def clock(out):
    import cv2

    video = cv2.VideoCapture(str(out / "hud.mkv"))
    if not video.isOpened():
        raise ValueError("Cannot open HUD for clock detection")
    if (
        video.get(cv2.CAP_PROP_FRAME_COUNT)
        <= CLOCK.first_seconds * STANDARD.sample_rate
    ):
        save(out, "clock.json", [])
        return
    import easyocr
    import torch

    torch.set_num_threads(3)
    reader = easyocr.Reader(
        ["en"],
        gpu=False,
        download_enabled=False,
        model_storage_directory=str(models / "ocr"),
        verbose=False,
    )
    rows = []
    for t in range(
        CLOCK.first_seconds,
        int(video.get(cv2.CAP_PROP_FRAME_COUNT) / video.get(cv2.CAP_PROP_FPS)),
        CLOCK.step_seconds,
    ):
        video.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, f = video.read()
        if ok:
            roi = STANDARD.clock.crop(f)
            img = cv2.resize(
                roi,
                None,
                fx=CLOCK.resize_factor,
                fy=CLOCK.resize_factor,
                interpolation=cv2.INTER_CUBIC,
            )
            words = reader.readtext(img, allowlist=CLOCK.allowlist, detail=0)
            rows.append([t, words])
    save(out, "clock.json", rows)
    print(rows)


if __name__ == "__main__":
    src = Path(sys.argv[1]).resolve()
    out, digest = edit_dir(src)
    out.mkdir(parents=True, exist_ok=True)
    mode = sys.argv[2]
    if mode == "prepare":
        prepare_media(src, out, digest, read(out / "settings.json", {}))
    elif mode == "speech":
        from commentary import transcribe

        transcribe(out, models, read(out / "settings.json", {}))
    elif mode == "ocr":
        clock(out)
