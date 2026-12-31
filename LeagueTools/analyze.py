import json
import subprocess as sp
import sys
from pathlib import Path

from detectors import CLOCK
from hud_geometry import STANDARD
from matches import edit_dir

root = Path(__file__).resolve().parents[1]
src = Path(sys.argv[1]).resolve()
out, digest = edit_dir(src)
out.mkdir(parents=True, exist_ok=True)
models = root / "Models"
mode = sys.argv[2]


def save(name, data):
    (out / name).write_text(json.dumps(data, indent=1), encoding="utf8")


if mode == "prepare":
    key = {"match": out.name, "sha256": digest}
    meta = out / "source.json"
    if meta.exists() and json.loads(meta.read_text()) != key:
        sys.exit(
            "Source changed. Rename the recording or archive the existing edit directory first."
        )
    save("source.json", key)
    from render import probe

    streams = probe(src)
    tracks = sum(s["codec_type"] == "audio" for s in streams)
    settings = out / "settings.json"
    cfg = (
        json.loads(settings.read_text(encoding="utf-8-sig"))
        if settings.exists()
        else {}
    )
    track = cfg.get("speech_track", 2 if tracks in (3, 4) else 1)
    if type(track) is not int or not 1 <= track <= tracks:
        sys.exit(
            "Check speech_track in settings.json against the recording's audio tracks"
        )
    print(
        f"Transcribing audio track {track} of {tracks}. Export uses track 1 unless a stem mix is configured."
    )
    from hud import FILTER
    from integrity import source_durations, validate_prepared
    from pipeline import code, stage, write

    source_durations(streams, track)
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

    def prepare():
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
        write(out / "hud-filter.json", FILTER)

    stage(
        out,
        "prepare",
        [digest, track, graph, code("analyze"), code("integrity")],
        [
            "scan.avi",
            "field.avi",
            "hud.mkv",
            "voice.wav",
            "speech_track.json",
            "hud-filter.json",
        ],
        prepare,
        validate=lambda deep: validate_prepared(out, streams, track, deep=deep),
    )
elif mode == "speech":
    from commentary import transcribe
    from pipeline import read

    transcribe(out, models, read(out / "settings.json", {}))
elif mode == "ocr":
    import cv2

    video = cv2.VideoCapture(str(out / "hud.mkv"))
    if not video.isOpened():
        raise ValueError("Cannot open HUD for clock detection")
    if (
        video.get(cv2.CAP_PROP_FRAME_COUNT)
        <= CLOCK.first_seconds * STANDARD.sample_rate
    ):
        save("clock.json", [])
        sys.exit(0)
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
    save("clock.json", rows)
    print(rows)
