#!/usr/bin/env python3
"""Fill the Shop column of the result tables from the Open Shop Channel.

Each result row is matched by name to an app in the repository and its Shop
cell becomes the current version, linked to the app's library page. The pages
are the retail list (compatibility.qmd) and the host VM list (host-vm.qmd).

Usage:
    python3 tools/osc_sync.py           # rewrite the result pages
    python3 tools/osc_sync.py --check   # exit 1 if any page is out of date
"""

from __future__ import annotations

import argparse
import sys

from osc import (
    RESULT_PAGES,
    SHOP_INDEX,
    fetch_apps,
    join_row,
    match,
    name_of,
    shop_cell,
    split_row,
)


def sync(path, apps) -> tuple[list[str], str]:
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    output: list[str] = []
    changes: list[str] = []

    for line in lines:
        cells = split_row(line)
        if cells is None or cells[0] == "Software":
            output.append(line)
            continue
        if len(cells) < SHOP_INDEX:
            output.append(line)  # not a result row
            continue
        name = name_of(cells[0])
        cell = shop_cell(match(apps, name))
        wanted = cells[:SHOP_INDEX] + [cell] + cells[SHOP_INDEX + 1:]
        if cells != wanted:
            old = cells[SHOP_INDEX] if len(cells) > SHOP_INDEX else "(missing)"
            changes.append(f"{name}: {old} -> {cell}")
        output.append(join_row(wanted) + "\n")

    return changes, "".join(output)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report drift and exit 1")
    args = parser.parse_args()

    apps = fetch_apps()
    stale = 0
    written: list[str] = []

    for path in RESULT_PAGES:
        changes, text = sync(path, apps)
        for change in changes:
            print(f"{path.name}: {change}")
        if not changes:
            continue
        stale += len(changes)
        if not args.check:
            path.write_text(text, encoding="utf-8")
            written.append(path.name)

    if args.check:
        if stale:
            print("Shop column is out of date.")
            return 1
        print("Shop column is up to date.")
        return 0

    if written:
        print("Updated " + ", ".join(written) + ".")
    else:
        print("No change.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
