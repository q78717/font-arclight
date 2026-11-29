#!/usr/bin/env python3
"""Mark the variable font's overlapping glyphs.

The variable masters keep their overlaps (each stroke is its own contour, see
arc_stroker.py). OVERLAP_SIMPLE on simple glyphs and OVERLAP_COMPOUND on composites
tell rasterizers (macOS in particular) to render those overlaps without seams. Only
glyphs that really overlap get the flag (FontBakery warns about the others): a glyph
overlaps when removing overlaps changes its area or contour count, at either end of the weight axis.
Rewrites the .ttf and its .woff2 in place.

Usage: python3 sources/vf_overlap_flags.py fonts/variable/Arclight[wght].ttf
"""
import os
import sys

import pathops
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import OVERLAP_COMPOUND, flagOverlapSimple


def overlaps(glyph, glyph_set):
    """True when removing overlaps changes the outline (components decomposed): its area,
    or its number of contours (a stroke that crosses itself, like the Bold backslash)."""
    rec = DecomposingRecordingPen(glyph_set)
    glyph.draw(rec)
    path = pathops.Path()
    rec.replay(path.getPen())
    signed = AreaPen()
    rec.replay(signed)
    before = len(list(path.contours))
    try:
        path.simplify(fix_winding=True)
    except pathops.PathOpsError:
        return True
    merged = AreaPen()
    path.draw(merged)
    return abs(abs(signed.value) - abs(merged.value)) > 1.0 or len(list(path.contours)) != before


def overlapping_glyphs(font):
    axis = font["fvar"].axes[0]
    names = set()
    for v in (axis.minValue, axis.maxValue):
        gs = font.getGlyphSet(location={axis.axisTag: v})
        names |= {n for n in font.getGlyphOrder() if overlaps(gs[n], gs)}
    return names


def set_overlap_flags(font):
    glyf = font["glyf"]
    hits = overlapping_glyphs(font)
    for name in font.getGlyphOrder():
        g = glyf[name]
        if g.isComposite():
            g.components[0].flags &= ~OVERLAP_COMPOUND
            if name in hits:
                g.components[0].flags |= OVERLAP_COMPOUND
        elif g.numberOfContours > 0:
            g.flags[0] &= ~flagOverlapSimple
            if name in hits:
                g.flags[0] |= flagOverlapSimple
    return len(hits)


if __name__ == "__main__":
    for path in sys.argv[1:]:
        font = TTFont(path)
        n = set_overlap_flags(font)
        font.save(path)
        woff2 = os.path.splitext(path)[0] + ".woff2"
        if os.path.exists(woff2):
            font = TTFont(path)
            font.flavor = "woff2"
            font.save(woff2)
        print(f"{path}: overlap flags on {n} glyphs")
