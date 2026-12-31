"""Sample the standard 16:9 League HUD. All times are recording seconds."""

import json
import re
import subprocess
from pathlib import Path

import cv2
import numpy as np
from detectors import HUD
from gameplay import number
from hud_geometry import STANDARD
from opening_score import parse_score
from pipeline import read, write
from regions import AnchorEvidence, HudObservation, supported

FILTER = STANDARD.filter
ROOT = Path(__file__).resolve().parents[1]


def proxy(src, out, profile=STANDARD):
    path = out / "hud.mkv"
    marker = out / "hud-filter.json"
    if not path.exists() or read(marker, None) != profile.filter:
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
                profile.filter,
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
        write(marker, None)
        tmp.replace(path)
        write(marker, profile.filter)
    return path


def kda_fields(frame, profile=STANDARD):
    # Split on narrow diagonal slashes. Normalize each number independently
    # so reaching 10 kills does not shift the death and assist counters.
    a = cv2.cvtColor(profile.kda.crop(frame), cv2.COLOR_BGR2GRAY)
    mask = (a > HUD.kda_brightness).astype("uint8")
    stats = cv2.connectedComponentsWithStats(mask)[2][1:]
    boxes = sorted(
        (int(x), int(w), int(area))
        for x, y, w, h, area in stats
        if HUD.glyph_height[0] <= h <= HUD.glyph_height[1]
    )
    div = [
        j
        for j, (x, w, area) in enumerate(boxes)
        if HUD.slash_width[0] <= w <= HUD.slash_width[1] and area < HUD.slash_area_limit
    ]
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
            cv2.resize(
                mask[:, lo:hi] * 255, HUD.field_size, interpolation=cv2.INTER_AREA
            )
        )
    return np.array(parts)


def empty_health(strip, profile):
    """Require the hollow zero and separated slash of the standard 0 / max label."""
    ink = profile.health_text.crop(strip).mean(axis=2) > HUD.health_text_brightness
    columns = np.flatnonzero(ink.any(axis=0))
    lo, hi = profile.zero_start
    if not len(columns) or not lo <= columns[0] <= hi:
        return False
    x = columns[0]
    glyph = ink[:, x : x + 15]
    return (
        glyph[0, 1:5].any()
        and glyph[2:6, :2].any(axis=1).all()
        and glyph[2:6, 4:6].any(axis=1).all()
        and not glyph[2:6, 2:4].any()
        and not glyph[:, 6:10].any()
        and glyph[:, 11:15].any()
    )


def health(frame, profile=STANDARD) -> float | None:
    strip = profile.health.crop(frame).astype("int16")
    b, g, r = cv2.split(strip)
    good = (
        (g > HUD.health_green)
        & (g - r > HUD.health_green_red)
        & (g - b > HUD.health_green_blue)
    ).sum(axis=0) >= HUD.health_rows
    # Exclude the green regen text at the right edge and bridge the HP numbers.
    regen = slice(*profile.regen_columns)
    good[regen] &= g[:, regen].mean(axis=0) > HUD.regen_green
    pos = np.where(good)[0]
    if not len(pos):
        return 0.0 if empty_health(strip, profile) else None
    if pos[0] > HUD.health_start_px:
        return None
    value = round(
        (np.split(pos, np.where(np.diff(pos) > HUD.health_gap_px)[0] + 1)[0][-1] + 1)
        / profile.health.width,
        2,
    )
    # A sliver below the rounding precision cannot confirm an empty bar.
    return float(value) if value else None


def recall(frame, profile=STANDARD):
    b, g, r = cv2.split(profile.recall.crop(frame).astype("int16"))
    # Channel bar has a dark border and a shrinking teal fill.
    teal = (
        (g > HUD.recall_green)
        & (g - r > HUD.recall_green_red)
        & (b - r > HUD.recall_blue_red)
        & (g >= b - HUD.recall_blue_margin)
    ).sum(axis=0) >= HUD.recall_rows
    if (
        profile.recall_border.crop(frame).mean() > HUD.recall_border
        or not teal[: HUD.recall_start_px].any()
    ):
        return 0.0
    return round(float(teal.mean()), 2)


def banner(frame, profile=STANDARD):
    # Gold lettering bounded by a dark outline in the announcement band.
    b, g, r = cv2.split(profile.banner.crop(frame).astype("int16"))
    return int(
        (
            (r > HUD.banner_red)
            & (g > HUD.banner_green)
            & (r - b > HUD.banner_red_blue)
            & (r - g < HUD.banner_red_green)
        ).sum()
    )


class OpeningReads:
    """Retry OCR while the initial KDA is unresolved, using distinct samples."""

    def __init__(self, recognize, sample_rate):
        self.recognize = recognize
        self.sample_rate = sample_rate
        self.reads = []
        self.last_valid = None
        self.visible_samples = 0
        self.confirmed = False

    def observe(self, t, img, changed=False):
        if self.confirmed or (self.reads and t <= self.reads[-1][0]):
            return
        self.visible_samples += 1
        if (
            self.visible_samples > HUD.opening_dense_seconds * self.sample_rate
            and self.reads
            and t - self.reads[-1][0] < HUD.opening_retry_seconds
            and not changed
        ):
            return
        score = self.recognize(img, "0123456789/")
        self.reads.append([t, score])
        value = parse_score(score)
        if value is not None:
            # Malformed OCR may occur between two matching readings. A different
            # parseable score starts a new candidate instead.
            self.confirmed = value == self.last_valid
            self.last_valid = value


def measure(path, offset, profile=STANDARD, *, opening=None):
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
        t = len(samples) / profile.sample_rate
        fields = (
            kda_fields(frame, profile) if t >= offset - HUD.kda_lead_seconds else None
        )
        hp = health(frame, profile)
        anchors = None
        if fields is None and t >= offset - HUD.kda_lead_seconds:
            green = frame[:, :, 1]
            level = number(profile.level.crop(green), "level")
            gold = number(profile.gold.crop(green), "gold")
            evidence = AnchorEvidence(
                health=hp is not None and hp > 0,
                level=level is not None and level > 0,
                gold=gold is not None,
            )
            if supported(evidence):
                anchors = evidence
        sample = HudObservation(hp, recall(frame, profile), fields is not None, anchors)
        samples.append(sample.to_row())
        icons.append(profile.inventory_proxy.crop(frame).copy())
        if fields is not None:
            changed = False
            if (
                prev is None
                or np.max(cv2.absdiff(fields, prev).mean(axis=(1, 2)))
                > HUD.kda_difference
            ):
                prev = fields
                new_at = t
                changed = True
            elif t - new_at >= HUD.stable_seconds and (
                last is None
                or np.max(cv2.absdiff(fields, last).mean(axis=(1, 2)))
                > HUD.kda_difference
            ):
                delta = (
                    []
                    if last is None
                    else cv2.absdiff(fields, last).mean(axis=(1, 2)).round(1).tolist()
                )
                changes.append([new_at, delta, profile.kda_ocr.crop(frame).copy()])
                last = fields
                changed = True
            if opening is not None and not opening.confirmed:
                opening.observe(t, profile.kda_ocr.crop(frame), changed)
        if (
            sample.in_game
            and t - since >= HUD.banner_spacing_seconds
            and banner(frame, profile) > HUD.banner_pixels
        ):
            candidates.append((t, profile.banner_ocr.crop(frame).copy()))
            since = t
    cap.release()
    return samples, changes, candidates, np.array(icons)


def extract(path, out, offset, profile=STANDARD):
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
            cv2.resize(gray, None, fx=HUD.ocr_scale, fy=HUD.ocr_scale),
            allowlist=allow,
            detail=0,
        )
        return "".join(res)

    opening = OpeningReads(recognize, profile.sample_rate)
    samples, changes, candidates, icons = measure(path, offset, profile, opening=opening)
    np.save(out / "slots.npy", icons)
    (out / "samples.json").write_text(json.dumps(samples))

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
        json.dumps(
            dict(scores=scores, banners=banners, opening_reads=opening.reads), indent=1
        )
    )
    print(
        len(scores),
        "score states,",
        len(candidates),
        "banner candidates,",
        len(banners),
        "objectives",
    )
