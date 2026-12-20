# Tucuxi compatibility site

Compatibility results for [Tucuxi](https://dev.tucuxi-emu.app), the experimental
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
- `compatibility.qmd` — the list itself, split into retail Wii U, host VM and
  untested tables
- `contributing.qmd` — how to report a result
- `custom.scss` — small theme adjustments on top of `cosmo`
- `assets/` — logo and images
- `tools/osc_sync.py` — fills the Shop column from the Open Shop Channel

## Open Shop Channel

The Shop column comes from the Open Shop Channel's Repository Manager API
(`https://hbb1.oscwii.org/api/v4/contents`). After adding or renaming a row,
refresh it:

```sh
python3 tools/osc_sync.py          # rewrite the Shop column
python3 tools/osc_sync.py --check  # exit 1 if it is stale
```

The script matches rows to apps by name and needs no network access to render
the site; the rendered values are committed.
