"""Cache patch-specific Data Dragon catalog and icon atlases. No media uploads."""

import json
import re
import subprocess
import sys

from items import DEFAULT_PATCH, ROOT


def fetch(patch):
    if not re.fullmatch(r"\d+\.\d+\.\d+", patch):
        raise ValueError("Use a numeric Data Dragon version such as 16.24.1")
    directory = ROOT / "Models/items" / patch
    directory.mkdir(parents=True, exist_ok=True)

    def download(path, name):
        dest = directory / name
        if not dest.is_file():
            tmp = dest.with_suffix(".partial")
            subprocess.run(
                [
                    "curl.exe",
                    "-fsS",
                    "--retry",
                    "2",
                    "--max-time",
                    "90",
                    f"https://ddragon.leagueoflegends.com/cdn/{patch}/{path}/{name}",
                    "-o",
                    str(tmp),
                ],
                check=True,
            )
            tmp.replace(dest)
        return dest

    data = json.loads(download("data/en_US", "item.json").read_text(encoding="utf8"))[
        "data"
    ]
    for name in sorted({row["image"]["sprite"] for row in data.values()}):
        if not re.fullmatch(r"item\d+\.png", name):
            raise ValueError("Unexpected atlas filename")
        download("img/sprite", name)
    print("Item catalog ready", directory)


if __name__ == "__main__":
    fetch(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PATCH)
