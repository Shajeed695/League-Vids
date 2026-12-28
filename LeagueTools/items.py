"""Inventory recognition and purchase accounting. Never redistribute icon files."""

import json
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATCH = "16.24.1"


def load_catalog(patch=DEFAULT_PATCH):
    folder = ROOT / "Models/items" / patch
    data = json.loads((folder / "item.json").read_text(encoding="utf8"))["data"]
    sheets = {}
    catalog = {}
    for key, row in data.items():
        if not row.get("maps", {}).get("11") or not row["gold"]["purchasable"]:
            continue
        img = row["image"]
        name = img["sprite"]
        if name not in sheets:
            sheets[name] = cv2.imread(str(folder / name))
        x, y = img["x"], img["y"]
        icon = sheets[name][y : y + img["h"], x : x + img["w"]]
        price = row["gold"]["total"]
        legendary = price >= 2000 and not row.get("into") and "Boots" not in row["tags"]
        catalog[key] = dict(
            name=row["name"],
            price=price,
            parts=row.get("from", []),
            legendary=legendary,
            icon=icon,
        )
    return catalog


def fingerprint(img):
    icon = cv2.resize(img, (28, 28), interpolation=cv2.INTER_AREA)[2:26, 2:26]
    arr = (
        cv2.resize(icon, (10, 10), interpolation=cv2.INTER_AREA)
        .astype("float32")
        .ravel()
    )
    arr -= arr.mean()
    return arr / max(np.linalg.norm(arr), 1)


def inventories(slots, catalog):
    keys = list(catalog)
    templates = np.stack([fingerprint(catalog[k]["icon"]) for k in keys])
    vectors = []
    indexes = []
    guesses = [[] for _ in slots]
    for i, img in enumerate(slots):
        for y in [2, 36]:
            for x in [2, 36, 71]:
                tile = img[y : y + 28, x : x + 28]
                if tile.std() > 16:
                    vectors.append(fingerprint(tile))
                    indexes.append(i)
    for k in range(0, len(vectors), 512):
        scores = np.stack(vectors[k : k + 512]) @ templates.T
        for j, row in enumerate(scores):
            best = row.argmax()
            if row[best] >= 0.64:
                guesses[indexes[k + j]].append(keys[best])
    return guesses


def stable(rows):
    # Vote on multiplicities, so slot rearrangements and duplicate swords work.
    counts = [Counter(row) for row in rows]
    if not counts:
        return Counter()
    return (
        Counter(
            {k: int(np.median([c[k] for c in counts])) for k in set().union(*counts)}
        )
        + Counter()
    )


def purchases(before, after, catalog):
    lost = Counter(before)
    gained = Counter(after)

    def credit(k):
        if k not in catalog:
            return 0
        if lost[k]:
            lost[k] -= 1
            return catalog[k]["price"]
        return sum(credit(p) for p in catalog[k]["parts"])

    result = []
    for k in sorted(
        gained.elements(),
        key=lambda k: (catalog[k]["legendary"], catalog[k]["price"]),
        reverse=True,
    ):
        item = catalog[k]
        if lost[k]:
            lost[k] -= 1
            continue
        paid = item["price"] - sum(credit(p) for p in item["parts"])
        if paid > 0:
            result.append(
                dict(id=k, name=item["name"], paid=paid, legendary=item["legendary"])
            )
    return result


def choose(rows, start, end, catalog, edges=None):
    if end - start <= 3:
        return None
    # Look only on the retained sides. Veto a candidate if the last visible
    # sample already contained it, even if the purchase was very recent.
    i, j = round(start * 2), round(end * 2)
    before = stable(rows[max(0, i - 5) : i])
    if i > 0:
        before |= Counter(rows[i - 1])
    after = stable(rows[j : j + 5])
    if j < len(rows):
        after &= Counter(rows[j])
    if edges is not None:
        before |= Counter(edges[0])
        after &= Counter(edges[1])
    # Active items disappear under cooldown numerals. A short absence
    # followed by the same icon is not another purchase.
    history = before.copy()
    for p in range(max(0, i - 50), i - 4, 4):
        history |= stable(rows[p : p + 4])
    options = [
        item
        for item in purchases(before, after, catalog)
        if after[item["id"]] > history[item["id"]]
    ]
    return max(options, key=lambda p: (p["legendary"], p["paid"]), default=None)
