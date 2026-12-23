#!/usr/bin/env python3
"""Generate the static JSON API from the compatibility tables.

GitHub Pages only serves static files, so the API is plain JSON committed to
the repo. The three result lists are parsed out of their .qmd sources — the
tables stay the single source of truth, the same way tools/osc_sync.py and
tools/osc_catalog.py already treat them.

Output (under api/, copied to docs/api/ by Quarto as a project resource):

    compatibility.json  retail Wii U results
    host-vm.json        host VM results
    untested.json       the generated untested catalogue
    index.json          manifest tying the three together

Every document carries a ``schema`` version and a ``generated_at`` timestamp
(UTC, set with SOURCE_DATE_EPOCH for reproducible builds). Result rows keep
the table's column names as keys; the Shop link is split into its label and
URL, and a ``slug`` is extracted from the OSC page URL when there is one.

Usage:
    python3 tools/api_json.py            # rewrite api/*.json
    python3 tools/api_json.py --check    # exit 1 if the entries are stale

Run it before `quarto render` so the JSON is copied into docs/.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from osc import ROOT, split_row  # noqa: E402

SCHEMA = 1
SITE = "https://compat.tucuxi-emu.app/"

RESULT_PAGES = {
    "compatibility": ROOT / "compatibility.qmd",
    "host-vm": ROOT / "host-vm.qmd",
}
CATALOG_PAGE = ROOT / "untested.qmd"
OUT_DIR = ROOT / "api"

OSC_PAGE = re.compile(r"https://oscwii\.org/library/app/([^)\s]+)")
LINK = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")


def plain(cell: str) -> str:
    """Strip markdown links and escaped pipes from a table cell."""
    text = re.sub(r"\[([^\]]*)\]\(([^)]*)\)", r"\1", cell)
    return text.replace("\\|", "|").replace("&lt;", "<").replace("&gt;", ">").strip()


def shop_fields(cell: str) -> dict:
    """Split a Shop cell like ``[v1.0](https://oscwii.org/library/app/x)``."""
    cell = cell.strip()
    if cell in ("", "—", "-"):
        return {"shop_version": None, "shop_url": None, "slug": None}
    match_ = LINK.search(cell)
    if not match_:
        return {"shop_version": plain(cell) or None, "shop_url": None, "slug": None}
    url = match_.group(2)
    slug = OSC_PAGE.search(url)
    return {
        "shop_version": match_.group(1).strip() or None,
        "shop_url": url,
        "slug": slug.group(1) if slug else None,
    }


def table_rows(path: Path, header: list[str]) -> list[list[str]]:
    """Data rows of the first table in path whose header matches."""
    rows: list[list[str]] = []
    found = False
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = split_row(line)
        if cells is None:
            continue
        if cells == header:
            found = True
            continue
        if found:
            if len(cells) != len(header):
                raise ValueError(
                    f"{path}: expected {len(header)} cells, got {len(cells)}: {line!r}"
                )
            rows.append(cells)
    if not found:
        raise ValueError(f"{path}: no table with header {header!r}")
    return rows


def generated_at() -> str:
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch:
        stamp = datetime.fromtimestamp(int(epoch), tz=timezone.utc)
    else:
        stamp = datetime.now(timezone.utc)
    return stamp.strftime("%Y-%m-%dT%H:%M:%SZ")


def result_doc(key: str, path: Path, generated: str) -> dict:
    with_speed = ["Software", "Type", "Region", "Status", "Build", "Speed", "Shop", "Notes"]
    without_speed = ["Software", "Type", "Region", "Status", "Build", "Shop", "Notes"]
    try:
        rows = table_rows(path, with_speed)
        has_speed = True
    except ValueError:
        rows = table_rows(path, without_speed)
        has_speed = False
    entries = []
    for cells in rows:
        if has_speed:
            name, type_, region, status, build, speed, shop, notes = cells
        else:
            name, type_, region, status, build, shop, notes = cells
            speed = None
        entry = {
            "name": plain(name),
            "type": plain(type_) or None,
            "region": plain(region) if plain(region) not in ("", "—", "-") else None,
            "status": plain(status),
            "build": plain(build) if plain(build) not in ("", "—", "-") else None,
        }
        if has_speed:
            entry["speed"] = plain(speed) if plain(speed) not in ("", "—", "-") else None
        entry.update(shop_fields(shop))
        entry["notes"] = plain(notes) or None
        entries.append(entry)
    return {
        "schema": SCHEMA,
        "list": key,
        "title": "Host VM" if key == "host-vm" else ("Retail Wii U" if key == "compatibility" else key),
        "generated_at": generated,
        "source": path.name,
        "count": len(entries),
        "entries": entries,
    }


def untested_doc(path: Path, generated: str) -> dict:
    header = ["Software", "Category", "Shop", "Notes"]
    entries = []
    for cells in table_rows(path, header):
        name, category, shop, notes = cells
        entries.append(
            {
                "name": plain(name),
                "category": plain(category) or None,
                **shop_fields(shop),
                "notes": plain(notes) if plain(notes) not in ("", "—", "-") else None,
            }
        )
    return {
        "schema": SCHEMA,
        "list": "untested",
        "title": "Untested",
        "generated_at": generated,
        "source": path.name,
        "count": len(entries),
        "entries": entries,
    }


def build_docs() -> dict[str, dict]:
    generated = generated_at()
    docs = {
        "compatibility.json": result_doc("compatibility", RESULT_PAGES["compatibility"], generated),
        "host-vm.json": result_doc("host-vm", RESULT_PAGES["host-vm"], generated),
        "untested.json": untested_doc(CATALOG_PAGE, generated),
    }
    docs["index.json"] = {
        "schema": SCHEMA,
        "name": "Tucuxi compatibility API",
        "description": (
            "Static JSON mirror of the compatibility tables. Files are "
            "generated by tools/api_json.py from the .qmd sources."
        ),
        "generated_at": generated,
        "lists": [
            {
                "id": "compatibility",
                "title": docs["compatibility.json"]["title"],
                "url": f"{SITE}api/compatibility.json",
                "count": docs["compatibility.json"]["count"],
            },
            {
                "id": "host-vm",
                "title": docs["host-vm.json"]["title"],
                "url": f"{SITE}api/host-vm.json",
                "count": docs["host-vm.json"]["count"],
            },
            {
                "id": "untested",
                "title": docs["untested.json"]["title"],
                "url": f"{SITE}api/untested.json",
                "count": docs["untested.json"]["count"],
            },
        ],
    }
    return docs


def render(doc: dict) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report drift and exit 1")
    args = parser.parse_args()

    try:
        docs = build_docs()
    except (ValueError, FileNotFoundError) as error:
        print(f"api_json: {error}", file=sys.stderr)
        return 2

    stale = []
    for filename, doc in docs.items():
        path = OUT_DIR / filename
        text = render(doc)
        if args.check:
            # generated_at changes every run, so compare entries only.
            try:
                current = json.loads(path.read_text(encoding="utf-8"))
            except (FileNotFoundError, json.JSONDecodeError):
                stale.append(filename)
                continue
            if {k: v for k, v in current.items() if k != "generated_at"} != {
                k: v for k, v in doc.items() if k != "generated_at"
            }:
                stale.append(filename)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    if args.check:
        if stale:
            print(
                "The JSON API is out of date; run tools/api_json.py. Stale: "
                + ", ".join(stale),
                file=sys.stderr,
            )
            return 1
        print("The JSON API is up to date.")
        return 0

    total = sum(d.get("count", 0) for n, d in docs.items() if n != "index.json")
    print(f"Wrote {len(docs)} files to {OUT_DIR.relative_to(ROOT)}/ ({total} entries).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
