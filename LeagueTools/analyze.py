import json
import subprocess as sp
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
src = Path(sys.argv[1]).resolve()
out = root / "Edits" / "League" / src.stem
out.mkdir(parents=True, exist_ok=True)
models = root / "Models"
mode = sys.argv[2]


def save(name, data):
    (out / name).write_text(json.dumps(data, indent=1), encoding="utf8")


if mode == "prepare":
    key = [str(src), src.stat().st_size, src.stat().st_mtime_ns]
    meta = out / "source.json"
    if meta.exists() and json.loads(meta.read_text()) != key:
        sys.exit(
            "Source changed. Rename the recording or archive the existing edit directory first."
        )
    save("source.json", key)
    from render import probe

    tracks = sum(s["codec_type"] == "audio" for s in probe(src))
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
    print(f"Transcribing audio track {track} of {tracks}. Export uses track 1.")
    cache = out / "speech_track.json"
    if (out / "ready").exists() and (
        json.loads(cache.read_text())
        if cache.exists()
        else (1 if tracks == 1 else None)
    ) != track:
        sys.exit(
            "Audio selection changed. Archive the edit directory before rebuilding analysis."
        )
    if not (out / "ready").exists():
        sp.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(src),
                "-vf",
                "fps=2,scale=320:180",
                "-an",
                "-c:v",
                "mjpeg",
                "-q:v",
                "4",
                str(out / "scan.avi"),
                "-map",
                f"0:a:{track - 1}",
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                str(out / "voice.wav"),
            ],
            check=True,
        )
        save("speech_track.json", track)
        (out / "ready").touch()
elif mode == "speech":
    from faster_whisper import WhisperModel

    m = WhisperModel(
        str(models / "tiny.en"), device="cpu", compute_type="int8", cpu_threads=5
    )
    segments, _ = m.transcribe(
        str(out / "voice.wav"),
        language="en",
        beam_size=1,
        vad_filter=True,
        word_timestamps=True,
        condition_on_previous_text=False,
    )
    rows = []
    for s in segments:
        for word in s.words or []:
            if (
                not rows
                or word.start - rows[-1][1] > 0.38
                or rows[-1][2].endswith((".", "?", "!"))
            ):
                rows.append(
                    [round(word.start, 2), round(word.end, 2), word.word.strip()]
                )
            else:
                rows[-1][1] = round(word.end, 2)
                rows[-1][2] += word.word
        if len(rows) % 50 == 0:
            print(round(s.end), "seconds processed", flush=True)
    save("speech.json", rows)
    print(len(rows), "speech segments")
elif mode == "ocr":
    import cv2
    import easyocr
    import torch

    torch.set_num_threads(3)
    reader = easyocr.Reader(
        ["en"], gpu=False, model_storage_directory=str(models / "ocr"), verbose=False
    )
    video = cv2.VideoCapture(str(src))
    rows = []
    for t in range(
        210, int(video.get(cv2.CAP_PROP_FRAME_COUNT) / video.get(cv2.CAP_PROP_FPS)), 120
    ):
        video.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, f = video.read()
        if ok:
            h, w = f.shape[:2]
            roi = f[: round(h * 0.028), round(w * 0.956) :]
            img = cv2.resize(roi, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
            words = reader.readtext(img, allowlist="0123456789:", detail=0)
            rows.append([t, words])
    save("clock.json", rows)
    print(rows)
