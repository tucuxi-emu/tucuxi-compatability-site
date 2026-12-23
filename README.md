# Tucuxi compatibility site

Compatibility results for [Tucuxi](https://www.tucuxi-emu.app), the experimental
Wii compatibility layer for Wii U.

Built with Quarto. The source lives at the repository root and the rendered site
is committed in `docs/`, which is what GitHub Pages serves.

## Build

Requires Quarto 1.11.9.

```sh
quarto render
```

Do not edit files in `docs/` by hand. Change the `.qmd` sources, `_quarto.yml`
or `custom.scss`, then render again.

## Layout

- `index.qmd` — overview and status labels
- `compatibility.qmd` — retail Wii U results
- `host-vm.qmd` — host VM results
- `untested.qmd` — the generated untested catalogue
- `contributing.qmd` — how to report a result
- `api.qmd` — documentation for the static JSON API
- `custom.scss` — small theme adjustments on top of `cosmo`
- `assets/` — logo and images
- `tools/osc.py` — shared Open Shop Channel helpers
- `tools/osc_sync.py` — fills the Shop column of the result tables
- `tools/osc_catalog.py` — builds the untested catalogue
- `tools/api_json.py` — builds the static JSON API (`api/*.json`)
- `api/` — the JSON API, copied to `docs/api/` on render

## Open Shop Channel

The Shop columns and the untested catalogue come from the Open Shop Channel's
Repository Manager API (`https://hbb1.oscwii.org/api/v4/contents`). After adding
or renaming a result row, refresh both:

```sh
python3 tools/osc_catalog.py       # rebuild untested.qmd
python3 tools/osc_sync.py          # rewrite the Shop column of both result pages

python3 tools/osc_catalog.py --check   # exit 1 if stale
python3 tools/osc_sync.py --check      # exit 1 if stale
```

`osc_catalog.py` lists every app the shop serves for Wii that has no result row,
so it leaves out vWii-only and Wii Mini-only apps. `osc_sync.py` matches rows in
`compatibility.qmd` and `host-vm.qmd` to apps by name, with one alias for the 240p
Test Suite. Both scripts need network access; rendering the site does not,
because the generated values are committed.

## JSON API

`python3 tools/api_json.py` turns the tables into static JSON under `api/`
(`compatibility.json`, `host-vm.json`, `untested.json`, plus an `index.json`
manifest). Run it after changing a table, before `quarto render`, so the files
are copied to `docs/api/` for GitHub Pages. `--check` exits 1 if the entries are
stale. The tables remain the source of truth.
