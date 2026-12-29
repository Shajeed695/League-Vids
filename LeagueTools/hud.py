"""Sample the standard 16:9 League HUD. All times are recording seconds."""

import json
import re
import subprocess
from pathlib import Path

import cv2
import numpy as np

FILTER = "[0:v]fps=2,scale=1920:1080,split=3[a][b][c];[a]crop=640:32:1280:0[x];[b]crop=640:300:640:780[y];[c]crop=640:112:640:50[z];[x][y][z]vstack=3"
ROOT = Path(__file__).resolve().parents[1]


def proxy(src, out):
    path = out / "hud.mkv"
    if not path.exists():
        tmp = out / "hud.partial.mkv"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(src),
                "-filter_complex",
                FILTER,
                "-an",
                "-c:v",
                "ffv1",
                "-level",
                "3",
                "-threads",
                "4",
                str(tmp),
            ],
            check=True,
        )
        tmp.replace(path)
    return path


def kda_fields(frame):
    # Split on narrow diagonal slashes. Normalize each number independently
    # so reaching 10 kills does not shift the death and assist counters.
    a = cv2.cvtColor(frame[5:25, 380:466], cv2.COLOR_BGR2GRAY)
    mask = (a > 142).astype("uint8")
    stats = cv2.connectedComponentsWithStats(mask)[2][1:]
    boxes = sorted(
        (int(x), int(w), int(area)) for x, y, w, h, area in stats if 10 <= h <= 15
    )
    div = [j for j, (x, w, area) in enumerate(boxes) if 4 <= w <= 8 and area < 24]
    if (
        len(div) != 2
        or not 1 <= div[0] <= 2
        or div[1] - div[0] not in (2, 3)
        or not 1 <= len(boxes) - div[1] - 1 <= 2
    ):
        return None
    parts = []
    for group in (boxes[: div[0]], boxes[div[0] + 1 : div[1]], boxes[div[1] + 1 :]):
        lo, hi = group[0][0], sum(group[-1][:2])
        parts.append(
            cv2.resize(mask[:, lo:hi] * 255, (16, 20), interpolation=cv2.INTER_AREA)
        )
    return np.array(parts)


def health(frame):
    strip = frame[297:304, 120:418].astype("int16")
    b, g, r = cv2.split(strip)
    good = ((g > 48) & (g - r > 19) & (g - b > 15)).sum(axis=0) >= 3
    # Exclude the green regen text at the right edge and bridge the HP numbers.
    good[262:296] &= g[:, 262:296].mean(axis=0) > 70
    pos = np.where(good)[0]
    if not len(pos) or pos[0] > 10:
        return 0.0
    return round(
        (np.split(pos, np.where(np.diff(pos) > 20)[0] + 1)[0][-1] + 1) / 298, 2
    )


def recall(frame):
    b, g, r = cv2.split(frame[48:55, 120:528].astype("int16"))
    # Channel bar has a dark border and a shrinking teal fill.
    teal = ((g > 65) & (g - r > 40) & (b - r > 28) & (g >= b - 24)).sum(axis=0) >= 5
    if frame[55:57, 122:520].mean() > 72 or not teal[:8].any():
        return 0.0
    return round(float(teal.mean()), 2)


def banner(frame):
    # Gold lettering bounded by a dark outline in the announcement band.
    b, g, r = cv2.split(frame[385:407, 80:560].astype("int16"))
    return int(((r > 167) & (g > 145) & (r - b > 38) & (r - g < 60)).sum())


def measure(path, offset):
    cap = cv2.VideoCapture(str(path))
    samples, candidates, icons = [], [], []
    last = None
    prev = None
    changes = []
    new_at = 0
    since = -20
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = len(samples) / 2
        fields = kda_fields(frame) if t >= offset - 3 else None
        samples.append([health(frame), recall(frame), int(fields is not None)])
        icons.append(frame[235:300, 441:577].copy())
        if fields is None:
            continue
        if prev is None or np.max(cv2.absdiff(fields, prev).mean(axis=(1, 2))) > 22:
            prev = fields
            new_at = t
        elif t - new_at >= 1 and (
            last is None or np.max(cv2.absdiff(fields, last).mean(axis=(1, 2))) > 22
        ):
            delta = (
                []
                if last is None
                else cv2.absdiff(fields, last).mean(axis=(1, 2)).round(1).tolist()
            )
            changes.append([new_at, delta, frame[3:26, 383:464].copy()])
            last = fields
        if t - since >= 4 and banner(frame) > 550:
            candidates.append((t, frame[374:415, 44:596].copy()))
            since = t
    cap.release()
    return samples, changes, candidates, np.array(icons)


def extract(path, out, offset):
    samples, changes, candidates, icons = measure(path, offset)
    np.save(out / "slots.npy", icons)
    (out / "samples.json").write_text(json.dumps(samples))
    import easyocr
    import torch

    torch.set_num_threads(3)
    reader = easyocr.Reader(
        ["en"],
        gpu=False,
        model_storage_directory=str(ROOT / "Models/ocr"),
        detector=False,
        download_enabled=False,
        verbose=False,
    )

    def recognize(img, allow):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        res = reader.recognize(
            cv2.resize(gray, None, fx=2, fy=2), allowlist=allow, detail=0
        )
        return "".join(res)

    scores = []
    for t, delta, img in changes:
        s = recognize(img, "0123456789/")
        scores.append([t, delta, s])
    banners = []
    for t, img in candidates:
        s = recognize(img, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ !")
        if re.search(
            "elder|soul|turret|tower|dragon|drake|nash|baron|herald|inhib|atakhan|void *grub",
            s,
            re.I,
        ):
            banners.append([t, s])
    (out / "counters.json").write_text(
        json.dumps(dict(scores=scores, banners=banners), indent=1)
    )
    print(
        len(scores),
        "score states,",
        len(candidates),
        "banner candidates,",
        len(banners),
        "objectives",
    )
