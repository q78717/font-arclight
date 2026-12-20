**Arclight 1.100** adds a variable font and is ready for Google Fonts.

**New in 1.100**
- Variable font `Arclight[wght].ttf` (plus `.woff2`): one file covering every weight from Light 300 to Bold 700, built from compatible masters that keep their overlaps

**What's in it**
- Three weights (Light 300, Regular 400, Bold 700) stroked from one set of monoline skeletons
- Full Google Fonts Latin Core character set: the Latin languages of Western, Central and Eastern Europe, with curly quotes, guillemets, currency signs and combining accents (320 glyphs per weight)
- Accented letters built from the base letter and a monoline mark; accents typed as separate combining marks are positioned too (`mark`), and `i`/`j` lose their dot under a top accent (`ccmp`)
- Kerning in every weight, measured from glyph profiles; accented letters share their base letter's kerning
- At least a 1.2 em line height, with vertical metrics that clear every glyph, including accented capitals (no clipping on Windows)
- Built with Google's toolchain: `sources/build_arclight.py` writes the UFO sources and `gftools builder` compiles and hints them
- FontBakery and fontspector (Google Fonts profile): 0 FAILs

**What's in the zip**
_Generated from the fonts when the release is published (`font-tools release-notes`)._
