#!/usr/bin/env python3
"""Fill the compatibility table's Shop column from the Open Shop Channel.

The Open Shop Channel's Repository Manager serves one JSON document with
every app in its repository. This script matches each table row's Software
name to that document and writes the shop version, linked to the app's
library page, into the table's Shop column.

Usage:
    python3 tools/osc_sync.py           # rewrite compatibility.qmd
    python3 tools/osc_sync.py --check   # exit 1 if the table is out of date

The API docs are at https://docs.oscwii.org/repository-manager/api/introduction;
the guidelines ask clients to identify themselves, so the request carries a
user agent. One request per run.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

API = "https://hbb1.oscwii.org/api/v4/contents"
PAGE = "https://oscwii.org/library/app/{slug}"
USER_AGENT = (
    "tucuxi-compatability-site/1.0 "
    "(+https://github.com/tucuxi-emu/tucuxi-compatability-site)"
)
TABLE = Path(__file__).resolve().parent.parent / "compatibility.qmd"

# Software, Type, Region, Status, Build, Shop, Notes.
SHOP_INDEX = 5

# Names the automatic match cannot make on its own: the shop's display name
# and slug both carry the build's " GX" suffix.
ALIASES = {
    "240p test suite": "240pSuite",
}


def normalise(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def fetch_apps() -> dict[str, dict]:
    request = urllib.request.Request(API, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        apps = json.load(response)
    by_name: dict[str, dict] = {}
    for app in apps:
        for key in {normalise(app["slug"]), normalise(app["name"])}:
            # An ambiguous name is dropped rather than guessed at.
            by_name[key] = app if key not in by_name else None
    return by_name


def match(apps: dict[str, dict], name: str) -> dict | None:
    alias = ALIASES.get(name.lower())
    if alias is not None:
        return apps.get(normalise(alias))
    return apps.get(normalise(name))


def shop_cell(app: dict | None) -> str:
    if app is None:
        return "—"
    url = PAGE.format(slug=app["slug"])
    version = (app.get("version") or "").strip()
    label = f"v{version}" if version else "Page"
    return f"[{label}]({url})"


def split_row(line: str) -> list[str] | None:
    stripped = line.strip()
    if not stripped.startswith("|"):
        return None
    cells = stripped[1:-1].split("|") if stripped.endswith("|") else stripped[1:].split("|")
    if cells and re.fullmatch(r":?-{2,}:?", cells[0].strip()):
        return None  # header separator
    return [cell.strip() for cell in cells]


def join_row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def name_of(cell: str) -> str:
    text = re.sub(r"<[^>]+>", "", cell)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return text.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report drift and exit 1")
    args = parser.parse_args()

    apps = fetch_apps()
    lines = TABLE.read_text(encoding="utf-8").splitlines(keepends=True)
    output: list[str] = []
    changes: list[str] = []

    for line in lines:
        cells = split_row(line)
        if cells is None or cells[0] == "Software":
            output.append(line)
            continue
        if len(cells) < SHOP_INDEX:
            output.append(line)
            continue
        name = name_of(cells[0])
        app = match(apps, name)
        cell = shop_cell(app)
        wanted = cells[:SHOP_INDEX] + [cell] + cells[SHOP_INDEX + 1:]
        if cells != wanted:
            old = cells[SHOP_INDEX] if len(cells) > SHOP_INDEX else "(missing)"
            changes.append(f"{name}: {old} -> {cell}")
        output.append(join_row(wanted) + "\n")

    if args.check:
        if changes:
            print("Shop column is out of date:")
            for change in changes:
                print("  " + change)
            return 1
        print("Shop column is up to date.")
        return 0

    TABLE.write_text("".join(output), encoding="utf-8")
    if changes:
        print("Updated the Shop column:")
        for change in changes:
            print("  " + change)
    else:
        print("No change.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
