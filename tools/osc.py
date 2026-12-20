"""Shared helpers for the Open Shop Channel integration.

The Repository Manager API serves one JSON document with every app in the
repository. Its docs are at
https://docs.oscwii.org/repository-manager/api/introduction and the guidelines
ask clients to identify themselves, so every request carries a user agent.
"""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

CONTENTS = "https://hbb1.oscwii.org/api/v4/contents"
INFORMATION = "https://hbb1.oscwii.org/api/v4/information"
PAGE = "https://oscwii.org/library/app/{slug}"
USER_AGENT = (
    "tucuxi-compatability-site/1.0 "
    "(+https://github.com/tucuxi-emu/tucuxi-compatability-site)"
)

ROOT = Path(__file__).resolve().parent.parent
RESULT_PAGES = (ROOT / "compatibility.qmd", ROOT / "host-vm.qmd")
CATALOG_PAGE = ROOT / "untested.qmd"

# Software, Type, Region, Status, Build, Shop, Notes.
SHOP_INDEX = 5

# Names the automatic match cannot make on its own: the shop's display name
# and slug both carry the build's " GX" suffix.
ALIASES = {
    "240p test suite": "240pSuite",
}


def normalise(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _get(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_apps() -> dict[str, dict | None]:
    """Every app, keyed by normalised slug and name; ambiguous names map to None."""
    by_name: dict[str, dict | None] = {}
    for app in _get(CONTENTS):
        for key in {normalise(app["slug"]), normalise(app["name"])}:
            by_name[key] = app if key not in by_name else None
    return by_name


def fetch_categories() -> dict[str, str]:
    info = _get(INFORMATION)
    return {c["name"]: c["display_name"] for c in info.get("available_categories", [])}


def match(apps: dict[str, dict | None], name: str) -> dict | None:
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
    inner = stripped[1:-1] if stripped.endswith("|") else stripped[1:]
    cells = re.split(r"(?<!\\)\|", inner)
    if cells and re.fullmatch(r":?-{2,}:?", cells[0].strip()):
        return None  # header separator
    return [cell.strip() for cell in cells]


def join_row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def name_of(cell: str) -> str:
    text = re.sub(r"<[^>]+>", "", cell)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = text.replace("\\|", "|").replace("&lt;", "<").replace("&gt;", ">")
    return text.strip()


def escape_cell(text: str) -> str:
    """Make a plain string safe inside a pipe table."""
    text = re.sub(r"\s+", " ", text).strip()
    return text.replace("|", r"\|").replace("<", "&lt;").replace(">", "&gt;")
