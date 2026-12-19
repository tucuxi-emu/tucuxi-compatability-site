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
- `compatibility.qmd` — the list itself
- `contributing.qmd` — how to report a result
- `custom.scss` — small theme adjustments on top of `cosmo`
- `assets/` — logo and images
