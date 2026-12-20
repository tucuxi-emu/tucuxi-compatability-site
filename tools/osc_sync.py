#!/usr/bin/env python3
"""Fill the compatibility table's Shop column from the Open Shop Channel.

Each result row is matched by name to an app in the repository and its Shop
cell becomes the current version, linked to the app's library page.

Usage:
    python3 tools/osc_sync.py           # rewrite compatibility.qmd
    python3 tools/osc_sync.py --check   # exit 1 if the table is out of date
"""

from __future__ import annotations

import argparse
import sys

from osc import SHOP_INDEX, TABLE, fetch_apps, join_row, match, name_of, shop_cell, split_row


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
            output.append(line)  # the untested catalogue has no Shop column
            continue
        name = name_of(cells[0])
        cell = shop_cell(match(apps, name))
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
