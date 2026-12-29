"""Half-second observations on the creator's standard League HUD."""

import json
from pathlib import Path

import cv2
import numpy as np

DIGITS = Path(__file__).with_name("digits.json")
BANK = {
    name: [
        (int(label), int(bits, 16))
        for label, shapes in group.items()
        for bits in shapes
    ]
    for name, group in json.loads(DIGITS.read_text()).items()
}
CENTRES = dict(Q=176, W=224, E=272, R=319, D=367, F=403)


def match(mask, name, limit):
    bits = int.from_bytes(np.packbits(mask).tobytes(), "big")
    errors = {}
    for digit, ref in BANK[name]:
        errors[digit] = min(errors.get(digit, 999), (ref ^ bits).bit_count())
    (score, digit), (second, _) = sorted((v, k) for k, v in errors.items())[:2]
    if score <= limit and second > score + 1:
        return digit


def number(plane, name):
    mask = (plane > 145).astype("uint8")
    if name == "level":
        return match(mask, name, 4)
    boxes = sorted(cv2.connectedComponentsWithStats(mask)[2][1:].tolist())
    if name in ("gold", "cs"):
        # Adjacent digits can touch diagonally after video compression.
        parts = []
        for x, y, w, h, area in boxes:
            while w > 11:
                split = min(
                    range(9, 11),
                    key=lambda i: int((mask[:, x + i - 1] & mask[:, x + i]).sum()),
                )
                parts.append((x, y, split, h, area))
                x += split
                w -= split
            parts.append((x, y, w, h, area))
        boxes = parts
    if not 1 <= len(boxes) <= (5 if name == "gold" else 3):
        return None
    value = 0
    for x, y, w, h, _ in boxes:
        if h < len(mask) - 1 or w > 11:
            return None
        glyph = cv2.resize(mask[:, x : x + w] * 255, (8, 12)) > 127
        digit = match(glyph, name, 15)
        if digit is None or (not digit and not value and len(boxes) > 1):
            return None
        value = 10 * value + digit
    return value


def hud_read(frame):
    green = frame[:, :, 1]
    row = dict(
        cs=number(green[9:21, 500:539], "cs"),
        gold=number(green[310:323, 473:530], "gold"),
        level=number(green[307:315, 76:90], "level"),
    )
    for key, x in CENTRES.items():
        spell = key in "DF"
        y, h, w = (249, 8, 13) if spell else (254, 11, 16)
        strip = frame[y : y + h, x - w : x + w]
        count = number(strip.min(2), "spell" if spell else "cast")
        icon = frame[241 : y + h + 3, x - w : x + w]
        colour = float(np.ptp(icon, axis=2).mean())
        ready = count is None and colour > 15 and icon.mean() > 42
        row[key] = (count, bool(ready))
    return row


def battlefield(frame):
    # Half-size picture. Look for a red strip, dark rails and level badge.
    area = frame[24:465, :900]
    red = cv2.inRange(area, (0, 0, 120), (142, 148, 255))
    red[cv2.subtract(area[:, :, 2], area[:, :, 1]) < 62] = 0
    bars = cv2.morphologyEx(red, cv2.MORPH_CLOSE, np.ones((1, 4), np.uint8))
    bars = cv2.morphologyEx(bars, cv2.MORPH_OPEN, np.ones((2, 16), np.uint8))
    enemy = False
    for x, y, w, h, _ in cv2.connectedComponentsWithStats(bars)[2][1:].tolist():
        if not (16 <= w <= 55 and 2 <= h <= 6 and x >= 13 and y >= 5 and y < 452 - 24):
            continue
        badge = area[y - 2 : y + 7, x - 12 : x - 1]
        blue, green, r = badge.mean(axis=(0, 1))
        if (
            badge.mean() < 73
            and r > max(blue, green) + 15
            and badge[:, :, 2].max() > 120
            and area[y - 4 : y, x : x + w].mean(axis=(1, 2)).min() < 83
            and area[y + h : y + h + 4, x : x + w].mean(axis=(1, 2)).min() < 88
        ):
            enemy = True
            break
    # Paired framed portraits on a coloured background in the top feed row.
    tile = frame[120:151, 934:958]
    edge = tile[:, 3:20].mean(axis=(1, 2))
    bg = frame[124:146, 919:923].mean(axis=(0, 1))
    feed = None
    if (
        edge[4] < 45
        and edge[23] < 72
        and tile[6:22, 2].mean() < 47
        and tile[6:22, 21].mean() < 82
        and abs(bg[0] - bg[2]) > 28
        and tile[5:23, 3:21].std() > 20
    ):
        feed = cv2.resize(tile[5:24, 4:21], (6, 6)).astype(float)
    return enemy, feed


def casts(rows, samples, cfg):
    flash = cfg.get("flash_slot", "D")
    if flash not in ("D", "F", None):
        raise ValueError("flash_slot must be D, F or null")
    result = []
    for key in CENTRES:
        until = 0
        for i in range(2, len(rows) - 3):
            n = rows[i][key][0]
            if (
                n is None
                or i < until
                or n < 2
                or not all(samples[j][2] and samples[j][0] > 0 for j in (i - 1, i))
            ):
                continue
            if not any(rows[j][key][1] for j in range(max(0, i - 5), i)):
                continue
            if any(rows[j][key][0] is not None for j in range(i - 2, i)):
                continue
            following = [r[key][0] for r in rows[i + 1 : i + 4]]
            # A static cost, a dim icon, CC or a single bad frame is not a cast.
            if (
                not any(v == n - 1 for v in following)
                or sum(v in (n, n - 1, n - 2) for v in following) < 2
            ):
                continue
            until = i + max(4, 2 * n - 5)
            kind = "flash" if key == flash else "summoner" if key in "DF" else key
            if kind == "R" and cfg.get("routine_r", False):
                kind = "routine_R"
            weight = {"R": 95, "flash": 95, "summoner": 80}.get(kind, 15)
            # A recast can temporarily hide the original basic ability timer.
            onset = i
            if key in "QWE":
                for j in range(max(1, i - 6), i - 2):
                    first = rows[j][key][0]
                    if (
                        first is not None
                        and abs(first - n - (i - j) / 2) <= 0.5
                        and rows[j - 1][key][1]
                        and samples[j][0]
                        and samples[j][2]
                    ):
                        onset, n = j, first
                        break
            result.append(
                (onset / 2, kind, f"{key} ready then {n}s countdown, priority {weight}")
            )
    return result


def interpret(rows, samples, cfg):
    events = casts(rows, samples, cfg)
    for name in ("cs", "level"):
        previous = None
        for i, row in enumerate(rows[:-1]):
            value = row[name]
            if value is None or not samples[i][2] or value != rows[i + 1][name]:
                continue
            if previous is not None:
                if value <= previous or value - previous > (
                    1 if name == "level" else 12
                ):
                    continue
                events.append((i / 2, name, f"{previous} to {value}"))
            previous = value
    for key in ("enemy", "feed"):
        for i, r in enumerate(rows):
            if r[key] and (
                key == "feed"
                or (
                    i + 1 < len(rows)
                    and rows[i + 1][key]
                    and (not i or not rows[i - 1][key])
                )
            ):
                events.append(
                    (
                        i / 2,
                        key,
                        "possible feed change"
                        if key == "feed"
                        else "sustained red bar",
                    )
                )
    # Link local evidence. A distant kill or basic cast alone is advisory.
    for i, r in enumerate(rows):
        if not r["enemy"] or not samples[i][0] or not samples[i][2]:
            continue
        nearby = {k for t, k, _ in events if abs(t - i / 2) <= 2}
        if nearby.intersection({"Q", "W", "E", "routine_R"}) and any(
            x["enemy"] for x in rows[i + 1 : i + 3]
        ):
            if not any(k == "trade" and abs(t - i / 2) < 5 for t, k, _ in events):
                events.append((i / 2, "trade", "enemy bar and local ability"))
    return sorted(events)


def scan(hud, field, samples):
    a, b = cv2.VideoCapture(str(hud)), cv2.VideoCapture(str(field))
    rows = []
    prev = None
    last = -10
    try:
        for i in range(len(samples)):
            ok, f = a.read()
            valid, g = b.read()
            if not ok or not valid:
                raise ValueError("Incomplete gameplay proxies")
            row = hud_read(f)
            enemy, feed = battlefield(g)
            changed = feed is not None and (
                prev is None or np.abs(prev - feed).mean() > 25
            )
            row.update(enemy=enemy, feed=bool(changed and i - last >= 3))
            if row["feed"]:
                last = i
            prev = feed
            rows.append(row)
    finally:
        a.release()
        b.release()
    return rows


def purchase_check(rows, left, right, paid):
    def balance(i):
        if not 0 <= i < len(rows):
            return None
        g = rows[i]["gold"]
        if g is not None and any(
            0 <= j < len(rows)
            and rows[j]["gold"] is not None
            and abs(rows[j]["gold"] - g) <= 5
            for j in (i - 1, i + 1)
        ):
            return g

    before, after = balance(int(left * 2) - 1), balance(int(right * 2))
    if before is None or after is None:
        return "unknown gold"
    drop = before - after
    status = (
        "consistent" if abs(drop - paid) <= 10 + 3 * (right - left) else "review spend"
    )
    return f"{status} (net drop {drop}, selected recipe {paid})"
