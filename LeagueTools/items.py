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
    path = folder / "item.json"
    if not path.is_file():
        raise ValueError(f"Missing item catalogue {path}. Check settings.json patch.")
    document = json.loads(path.read_text(encoding="utf8"))
    if document.get("version") != patch:
        raise ValueError(
            f"Item catalogue version does not match configured patch {patch}"
        )
    data = document["data"]
    sheets = {}
    catalog = {}
    for key, row in data.items():
        if not row.get("maps", {}).get("11") or not row["gold"]["purchasable"]:
            continue
        img = row["image"]
        name = img["sprite"]
        if name not in sheets:
            sheets[name] = cv2.imread(str(folder / name))
            if sheets[name] is None:
                raise ValueError(
                    f"Missing or unreadable sprite sheet {name} for {patch}"
                )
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


TRINKETS = ("3340", "3363", "3364")
POTIONS = {"2003", "2031", "2033"}


def trinket_ids(slots, catalog):
    """Read only the separate trinket tile. Unknowns never vote for a swap."""
    keys = [k for k in TRINKETS if k in catalog]
    if len(keys) < 2:
        return [None] * len(slots)
    templates = np.stack([fingerprint(catalog[k]["icon"]) for k in keys])
    result = []
    for frame in slots:
        tile = frame[5:31, 106:132]
        if tile.shape[:2] != (26, 26) or tile.std() < 16:
            result.append(None)
            continue
        scores = templates @ fingerprint(tile)
        first, second = np.argsort(scores)[-2:][::-1]
        result.append(
            keys[first]
            if scores[first] >= 0.60 and scores[first] - scores[second] >= 0.15
            else None
        )
    return result


def swap(ids, i, j):
    if ids is None or not 0 < i <= j < len(ids):
        return None
    old, new = ids[i - 1], ids[j]
    if (
        old
        and new
        and old != new
        and ids[max(0, i - 5) : i].count(old) >= 3
        and ids[j : j + 5].count(new) >= 3
    ):
        return old, new


def choose(rows, start, end, catalog, edges=None, trinkets=None, exact_trinkets=None):
    if end <= start:
        return None
    # Look only on the retained sides. Veto a candidate if the last visible
    # sample already contained it, even if the purchase was very recent.
    i, j = min(len(rows), round(start * 2)), round(end * 2)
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
        if item["id"] != "2055"
        and after[item["id"]] > history[item["id"]]
        and not (item["id"] in POTIONS and history[item["id"]])
    ]
    regular = [item for item in options if item["id"] not in POTIONS]
    if regular:
        return max(regular, key=lambda p: (p["legendary"], p["paid"]))
    change = swap(trinkets, i, j)
    if change and (edges is None or change == tuple(exact_trinkets or ())):
        key = change[1]
        return dict(id=key, name=catalog[key]["name"], paid=0, legendary=False)
    return max(options, key=lambda p: p["paid"], default=None)
