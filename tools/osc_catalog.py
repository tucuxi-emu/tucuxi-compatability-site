#!/usr/bin/env python3
"""Fill the untested catalogue from the Open Shop Channel.

Every Wii app in the repository that has no result row on the page becomes an
Untested row, with its shop category, current version and short description.
Apps the shop lists only for vWii or the Wii Mini are left out, because the
page is about Wii software.

The table lives between the osc-catalog markers in compatibility.qmd. Rows in
the result tables are excluded by name.

Usage:
    python3 tools/osc_catalog.py           # rewrite the catalogue
    python3 tools/osc_catalog.py --check   # exit 1 if it is out of date
"""

from __future__ import annotations

import argparse
import re
import sys

from osc import (
    CATALOG_PAGE,
    RESULT_PAGES,
    SHOP_INDEX,
    escape_cell,
    fetch_apps,
    fetch_categories,
    join_row,
    match,
    name_of,
    normalise,
    shop_cell,
    split_row,
)

BEGIN = "<!-- osc-catalog:begin -->"
END = "<!-- osc-catalog:end -->"
BLOCK = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)


def listed_slugs(apps: dict) -> set[str]:
    """Slugs that already have a result row on one of the result pages."""
    slugs: set[str] = set()
    for path in RESULT_PAGES:
        for line in path.read_text(encoding="utf-8").splitlines():
            cells = split_row(line)
            if not cells or cells[0] == "Software" or len(cells) < SHOP_INDEX:
                continue
            app = match(apps, name_of(cells[0]))
            if app:
                slugs.add(app["slug"])
    return slugs


def catalogue(apps: dict, categories: dict[str, str], skip: set[str]) -> list[str]:
    rows = [
        app
        for app in {app["slug"]: app for app in apps.values() if app}.values()
        if app["slug"] not in skip
        and "wii" in [p.lower() for p in app.get("supported_platforms", [])]
    ]
    rows.sort(key=lambda app: app["name"].casefold())
    lines = [
        "| Software | Category | Shop | Notes |",
        "|:--|:--|:--|:--|",
    ]
    for app in rows:
        name = escape_cell(app["name"])
        category = categories.get(app["category"], app["category"].title())
        short = (app["description"].get("short") or "").strip()
        lines.append(
            join_row([name, category, shop_cell(app), escape_cell(short) if short else "—"])
        )
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report drift and exit 1")
    args = parser.parse_args()

    text = CATALOG_PAGE.read_text(encoding="utf-8")
    if not BLOCK.search(text):
        print(f"{CATALOG_PAGE} has no {BEGIN} … {END} block", file=sys.stderr)
        return 2

    apps = fetch_apps()
    rows = catalogue(apps, fetch_categories(), listed_slugs(apps))
    block = "\n".join([BEGIN, *rows, END])
    updated = BLOCK.sub(lambda _: block, text)

    if args.check:
        if updated != text:
            print("The untested catalogue is out of date; run tools/osc_catalog.py.")
            return 1
        print(f"The untested catalogue is up to date ({len(rows) - 2} apps).")
        return 0

    CATALOG_PAGE.write_text(updated, encoding="utf-8")
    print(f"Wrote {len(rows) - 2} untested apps.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
