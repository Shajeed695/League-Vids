"""Half-second observations on the creator's standard League HUD."""

import json
from pathlib import Path

import cv2
import numpy as np
from detectors import BATTLEFIELD, DIGIT, GAMEPLAY, SPELL
from hud_geometry import STANDARD
from regions import observations

DIGITS = Path(__file__).with_name("digits.json")
BANK = {
    name: [
        (int(label), int(bits, 16))
        for label, shapes in group.items()
        for bits in shapes
    ]
    for name, group in json.loads(DIGITS.read_text()).items()
}
CENTRES = dict(STANDARD.spell_centres)


def match(mask, name, limit):
    bits = int.from_bytes(np.packbits(mask).tobytes(), "big")
    errors = {}
    for digit, ref in BANK[name]:
        errors[digit] = min(errors.get(digit, 999), (ref ^ bits).bit_count())
    (score, digit), (second, _) = sorted((v, k) for k, v in errors.items())[:2]
    if score <= limit and second > score + DIGIT.runner_up_margin:
        return digit


def number(plane, name):
    mask = (plane > DIGIT.brightness).astype("uint8")
    if name == "level":
        return match(mask, name, DIGIT.level_error)
    boxes = sorted(cv2.connectedComponentsWithStats(mask)[2][1:].tolist())
    if name in ("gold", "cs"):
        # Adjacent digits can touch diagonally after video compression.
        parts = []
        for x, y, w, h, area in boxes:
            while w > DIGIT.max_glyph_width:
                split = min(
                    DIGIT.split_widths,
                    key=lambda i: int((mask[:, x + i - 1] & mask[:, x + i]).sum()),
                )
                parts.append((x, y, split, h, area))
                x += split
                w -= split
            parts.append((x, y, w, h, area))
        boxes = parts
    if (
        not 1
        <= len(boxes)
        <= (DIGIT.max_gold_digits if name == "gold" else DIGIT.max_other_digits)
    ):
        return None
    value = 0
    for x, y, w, h, _ in boxes:
        if h < len(mask) - DIGIT.missing_height or w > DIGIT.max_glyph_width:
            return None
        glyph = (
            cv2.resize(mask[:, x : x + w] * 255, DIGIT.glyph_size)
            > DIGIT.normalized_brightness
        )
        digit = match(glyph, name, DIGIT.digit_error)
        if digit is None or (not digit and not value and len(boxes) > 1):
            return None
        value = 10 * value + digit
    return value


def hud_read(frame, profile=STANDARD):
    green = frame[:, :, 1]
    row = dict(
        cs=number(profile.cs.crop(green), "cs"),
        gold=number(profile.gold.crop(green), "gold"),
        level=number(profile.level.crop(green), "level"),
    )
    for key, _ in profile.spell_centres:
        spell = key in "DF"
        strip = profile.spell_count(key).crop(frame)
        count = number(strip.min(2), "spell" if spell else "cast")
        icon = profile.spell_icon(key).crop(frame)
        colour = float(np.ptp(icon, axis=2).mean())
        ready = (
            count is None
            and colour > SPELL.ready_colour
            and icon.mean() > SPELL.ready_brightness
        )
        row[key] = (count, bool(ready))
    return row


def battlefield(frame, profile=STANDARD):
    # Half-size picture. Look for a red strip, dark rails and level badge.
    area = profile.battlefield.crop(frame)
    red = cv2.inRange(area, BATTLEFIELD.red_min, BATTLEFIELD.red_max)
    red[
        cv2.subtract(area[:, :, 2], area[:, :, 1]) < BATTLEFIELD.red_green_difference
    ] = 0
    bars = cv2.morphologyEx(
        red, cv2.MORPH_CLOSE, np.ones(BATTLEFIELD.close_kernel, np.uint8)
    )
    bars = cv2.morphologyEx(
        bars, cv2.MORPH_OPEN, np.ones(BATTLEFIELD.open_kernel, np.uint8)
    )
    enemy = False
    for x, y, w, h, _ in cv2.connectedComponentsWithStats(bars)[2][1:].tolist():
        min_w, max_w = BATTLEFIELD.bar_width
        min_h, max_h = BATTLEFIELD.bar_height
        if not (
            min_w <= w <= max_w
            and min_h <= h <= max_h
            and x >= BATTLEFIELD.bar_min_x
            and BATTLEFIELD.bar_min_y <= y < BATTLEFIELD.bar_max_y
        ):
            continue
        badge = area[y - 2 : y + 7, x - 12 : x - 1]
        blue, green, r = badge.mean(axis=(0, 1))
        if (
            badge.mean() < BATTLEFIELD.badge_brightness
            and r > max(blue, green) + BATTLEFIELD.badge_red_difference
            and badge[:, :, 2].max() > BATTLEFIELD.badge_peak_red
            and area[y - 4 : y, x : x + w].mean(axis=(1, 2)).min()
            < BATTLEFIELD.upper_rail_brightness
            and area[y + h : y + h + 4, x : x + w].mean(axis=(1, 2)).min()
            < BATTLEFIELD.lower_rail_brightness
        ):
            enemy = True
            break
    # Paired framed portraits on a coloured background in the top feed row.
    tile = profile.feed_tile.crop(frame)
    bg = profile.feed_background.crop(frame).mean(axis=(0, 1))
    feed = None
    if (
        profile.feed_top.crop(tile).mean() < BATTLEFIELD.feed_top_edge
        and profile.feed_bottom.crop(tile).mean() < BATTLEFIELD.feed_bottom_edge
        and profile.feed_left.crop(tile).mean() < BATTLEFIELD.feed_left_edge
        and profile.feed_right.crop(tile).mean() < BATTLEFIELD.feed_right_edge
        and abs(bg[0] - bg[2]) > BATTLEFIELD.feed_bg_difference
        and profile.feed_texture.crop(tile).std() > BATTLEFIELD.feed_texture
    ):
        feed = cv2.resize(
            profile.feed_portrait.crop(tile), BATTLEFIELD.feed_size
        ).astype(float)
    return enemy, feed


def casts(rows, samples, cfg):
    samples = observations(samples)
    flash = cfg.get("flash_slot", "D")
    if flash not in ("D", "F", None):
        raise ValueError("flash_slot must be D, F or null")
    result = []
    for key in CENTRES:
        until = 0
        for i in range(SPELL.preceding_samples, len(rows) - SPELL.following_samples):
            n = rows[i][key][0]
            if (
                n is None
                or i < until
                or n < SPELL.min_countdown
                or not all(samples[j].in_game and samples[j].alive for j in (i - 1, i))
            ):
                continue
            if not any(
                rows[j][key][1] for j in range(max(0, i - SPELL.ready_lookback), i)
            ):
                continue
            if any(
                rows[j][key][0] is not None
                for j in range(i - SPELL.preceding_samples, i)
            ):
                continue
            following = [
                r[key][0] for r in rows[i + 1 : i + 1 + SPELL.following_samples]
            ]
            # A static cost, a dim icon, CC or a single bad frame is not a cast.
            if (
                not any(v == n - 1 for v in following)
                or sum(v in (n, n - 1, n - 2) for v in following)
                < SPELL.consistent_samples
            ):
                continue
            until = i + max(
                SPELL.cooldown_min_samples,
                STANDARD.sample_rate * n - SPELL.cooldown_offset_samples,
            )
            kind = "flash" if key == flash else "summoner" if key in "DF" else key
            if kind == "R" and cfg.get("routine_r", False):
                kind = "routine_R"
            weight = {"R": 95, "flash": 95, "summoner": 80}.get(kind, 15)
            # A recast can temporarily hide the original basic ability timer.
            onset = i
            if key in "QWE":
                for j in range(
                    max(1, i - SPELL.recast_lookback), i - SPELL.preceding_samples
                ):
                    first = rows[j][key][0]
                    if (
                        first is not None
                        and abs(first - n - (i - j) / STANDARD.sample_rate)
                        <= SPELL.recast_tolerance_seconds
                        and rows[j - 1][key][1]
                        and samples[j].alive
                        and samples[j].in_game
                    ):
                        onset, n = j, first
                        break
            result.append(
                (
                    onset / STANDARD.sample_rate,
                    kind,
                    f"{key} ready then {n}s countdown, priority {weight}",
                )
            )
    return result


def interpret(rows, samples, cfg):
    samples = observations(samples)
    events = casts(rows, samples, cfg)
    for name in ("cs", "level"):
        previous = None
        for i, row in enumerate(rows[:-1]):
            value = row[name]
            if value is None or not samples[i].in_game or value != rows[i + 1][name]:
                continue
            if previous is not None:
                if value <= previous or value - previous > (
                    GAMEPLAY.max_level_change
                    if name == "level"
                    else GAMEPLAY.max_cs_change
                ):
                    continue
                events.append(
                    (i / STANDARD.sample_rate, name, f"{previous} to {value}")
                )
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
                        i / STANDARD.sample_rate,
                        key,
                        "possible feed change"
                        if key == "feed"
                        else "sustained red bar",
                    )
                )
    # Link local evidence. A distant kill or basic cast alone is advisory.
    for i, r in enumerate(rows):
        if not r["enemy"] or not samples[i].alive or not samples[i].in_game:
            continue
        time = i / STANDARD.sample_rate
        nearby = {
            k for t, k, _ in events if abs(t - time) <= GAMEPLAY.trade_nearby_seconds
        }
        if nearby.intersection({"Q", "W", "E", "routine_R"}) and any(
            x["enemy"] for x in rows[i + 1 : i + 1 + GAMEPLAY.trade_enemy_samples]
        ):
            if not any(
                k == "trade" and abs(t - time) < GAMEPLAY.trade_spacing_seconds
                for t, k, _ in events
            ):
                events.append((time, "trade", "enemy bar and local ability"))
    return sorted(events)


def scan(hud, field, samples, profile=STANDARD):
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
            row = hud_read(f, profile)
            enemy, feed = battlefield(g, profile)
            changed = feed is not None and (
                prev is None or np.abs(prev - feed).mean() > BATTLEFIELD.feed_change
            )
            row.update(
                enemy=enemy,
                feed=bool(changed and i - last >= BATTLEFIELD.feed_spacing_samples),
            )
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
            and abs(rows[j]["gold"] - g) <= GAMEPLAY.balance_tolerance
            for j in (i - 1, i + 1)
        ):
            return g

    before = balance(int(left * STANDARD.sample_rate) - 1)
    after = balance(int(right * STANDARD.sample_rate))
    if before is None or after is None:
        return "unknown gold"
    drop = before - after
    status = (
        "consistent"
        if abs(drop - paid)
        <= GAMEPLAY.spend_tolerance
        + GAMEPLAY.spend_tolerance_per_second * (right - left)
        else "review spend"
    )
    return f"{status} (net drop {drop}, selected recipe {paid})"
