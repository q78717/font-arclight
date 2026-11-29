#!/usr/bin/env bash
# Build Arclight in one command:  sources/build.sh
#   1. sources/build_arclight.py strokes every glyph skeleton and writes the Light, Regular and Bold
#      UFOs (sources/ufo), plus the variable-font masters (sources/ufo-vf) and Arclight.designspace
#   2. gftools builder compiles, hints and checks the statics into fonts/ttf and fonts/webfonts,
#      and the variable font (wght 300-700) into fonts/variable
#   3. a STAT table is added to the statics, overlap flags to the variable font, the specimen page
#      is rebuilt, and the fonts are smoke-tested
set -euo pipefail
cd "$(dirname "$0")/.."
# Build venv: $FONT_VENV (set by make), else the shared ../.venv-fonts, else ./venv.
for v in "${FONT_VENV:-}" "$PWD/../.venv-fonts" "$PWD/venv"; do
  if [ -n "$v" ] && [ -x "$v/bin/python3" ]; then export PATH="$v/bin:$PATH"; break; fi
done
python3 sources/build_arclight.py --ufo sources/ufo --vf-ufo sources/ufo-vf
(cd sources && gftools builder config.yaml && gftools builder config-variable.yaml)
python3 sources/vf_overlap_flags.py "fonts/variable/Arclight[wght].ttf"
font-tools add-stat fonts/ttf fonts/webfonts
python3 sources/build_specimen.py --fonts fonts/webfonts --out documentation/specimen/index.html
# Short segments: the 45-degree pieces of the small round caps and joins are under FontBakery's
# 0.6% rule (a WARN there). Jaggy: the cusp where the arc of @ meets its stem is drawn that way;
# in the variable font also where two overlapping strokes meet inside the ink (Y, k, backslash).
fonts=(fonts/ttf/Arclight-Light.ttf fonts/ttf/Arclight-Regular.ttf fonts/ttf/Arclight-Bold.ttf "fonts/variable/Arclight[wght].ttf")
font-tools check-font "${fonts[@]}" --kern To --kern LT --kern Yo --skip short-segments --skip jaggy
