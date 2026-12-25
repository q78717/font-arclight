# Arclight

![Arclight: monoline display type from arcs and straights](documentation/images/arclight-banner.png)

Arclight is a monoline display typeface built from arcs and straights only. Every glyph is a single centre line stroked with round caps and round joins, so the face has one stroke thickness everywhere: no contrast, no corners, and no counters cut by hand. It comes in three weights, Light, Regular and Bold, all stroked from the same skeletons, and as a variable font with every weight from 300 to 700.

**[Download the fonts](https://github.com/q78717/font-arclight/releases/latest)** · open `documentation/specimen/index.html` for the interactive specimen

## Goals
- Arclight: a monoline display typeface from arcs and straights, free under the SIL Open Font License.
- Built reproducibly from source with the shared font-tools pipeline.
- Accepted into Google Fonts.

## Features
- Light, Regular and Bold statics plus a variable font (wght 300–700).
- One centre-line stroke with round caps and joins: no contrast.
- Interactive specimen in `documentation/specimen/`.

## Status
Version 1.100 with the variable font released 2026-12-19; ready for a Google Fonts submission. Open items: `todos.md`, section "font-arclight".

## Weights

![Light, Regular and Bold](documentation/images/weights.png)

| Style | Weight | Stroke (design units) |
|---|---|---|
| Light | 300 | 5.0 |
| Regular | 400 | 7.5 |
| Bold | 700 | 12.0 |

The variable font `Arclight[wght].ttf` (`fonts/variable/`) covers the whole range on one `wght` axis, 300 to 700, with named instances Light, Regular, Medium, SemiBold and Bold. Its stroke width grows in a straight line from Light to Regular and from Regular to Bold, and at 300, 400 and 700 it matches the static fonts.

## Character set

Arclight covers the Google Fonts Latin Core set (Latin-1 and Latin Extended-A: about 230 characters, including accented letters for Western, Central and Eastern European languages), with kerning and mark positioning in every weight. Arclight is a display face, and it reads best at 24 px and up.

![Glyph set](documentation/images/glyphs.png)

## Using the fonts

**Desktop:** download the latest release and install the `.ttf` files, or the variable `Arclight[wght].ttf` for every weight in one file.

**Web:** use the `.woff2` files, or one variable font for all weights:

```css
@font-face {
  font-family: "Arclight";
  src: url("Arclight[wght].woff2") format("woff2");
  font-weight: 300 700;
  font-display: swap;
}
```

Or the static files:

```css
@font-face {
  font-family: "Arclight";
  src: url("Arclight-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: swap;
}
/* repeat for 300 (Light) and 700 (Bold) */
```

## Building from source

Every glyph is an SVG path on a 200-unit design grid in `sources/build_arclight.py`. The script strokes each path with `skia-pathops` at three widths and writes the Light, Regular and Bold UFO sources in `sources/ufo/`. Those outlines have their overlaps removed, which gives each weight different points, so the variable font is built from a second set of masters in `sources/ufo-vf/`: `sources/arc_stroker.py` strokes every weight with the same points and keeps the overlaps, which variable fonts allow (see DESIGN.md). [gftools builder](https://github.com/googlefonts/gftools) then compiles and hints the fonts. The repository follows the [Google Fonts project template](https://github.com/googlefonts/googlefonts-project-template), and the shared targets and workflows come from [font-tools](https://github.com/q78717/font-tools).

```sh
make build    # sets up the venv (../.venv-fonts if present, else venv/), then runs sources/build.sh
make test     # checks the fonts with fontspector (cargo binstall fontspector)
make qa       # checks the fonts with FontBakery (googlefonts + universal profiles)
make proof    # HTML proofs in out/proof (cargo binstall diffenator3)
make images   # redraws the PNG images in documentation/
```

`sources/build.sh` runs the whole build in one command:

1. It writes `sources/ufo/`, `sources/ufo-vf/` and `sources/Arclight.designspace`.
2. It compiles `sources/config.yaml` into `fonts/ttf/` and `fonts/webfonts/`, and `sources/config-variable.yaml` into `fonts/variable/`.
3. It adds a `STAT` table to the static fonts and sets the overlap flags in the variable font (`sources/vf_overlap_flags.py`).
4. It rebuilds `documentation/specimen/index.html`.
5. It runs `font-tools check-font` (outline quality, zones, kerning, metrics). See DESIGN.md for the QA status.

Dependencies are listed in `requirements.in`, and `make update` regenerates the pinned `requirements.txt`. FontBakery uses a separate environment built from `requirements-qa.txt`.

## Licence

Copyright 2026 The Arclight Project Authors. Arclight is licensed under the [SIL Open Font License 1.1](OFL.txt). You can use, modify, and redistribute it freely, including commercially, but you may not sell the fonts on their own.
