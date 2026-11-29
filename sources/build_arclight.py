#!/usr/bin/env python3
"""
Arclight: write the Light, Regular and Bold UFO sources from monoline SVG skeletons.

Design grid (SVG, y down):  cap 20 · x-height 70 · baseline 130 · descender 170
Font grid  (y up, 1000 upm): scale 6.4  ->  cap 704 · x-height 384 · desc -256

Each glyph is a monoline path. Skia expands the stroke (round cap + round join),
simplify() removes the self-overlap and conics become quadratics. The UFOs keep
PostScript contour direction; gftools builder (ufo2ft) reverses it for TrueType,
compiles, hints and writes fonts/ttf and fonts/webfonts.

The variable font (wght 300-700) needs masters whose outlines interpolate, which
the overlap-removed outlines above do not (each weight is cleaned up differently).
`--vf-ufo` also writes such masters: the same glyphs, advances, anchors, components
and kerning, with outlines from sources/arc_stroker.py, which strokes every weight
with the same points (overlaps kept, as variable fonts allow) - plus
sources/Arclight.designspace.

Usage: python3 sources/build_arclight.py --ufo sources/ufo --vf-ufo sources/ufo-vf
"""
import argparse
import math
import os
import shutil

import numpy as np
import pathops
import ufoLib2
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.basePen import BasePen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.agl import UV2AGL
from fontTools.misc.transform import Transform
from fontTools.svgLib.path import parse_path
from font_tools.metrics import apply as apply_vertical_metrics, ink_extents
from font_tools.ufo import set_font_info
from font_tools.accents import LATIN_CORE_COMPOSITES, ccmp_fea as accent_ccmp_fea, glyph_name as accent_glyph_name, latin_core_composites
from font_tools.outline import flatten
from font_tools.kern import group_kerning, kern_pairs, profile as kern_profile
from ufoLib2.objects import Anchor, Component
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, InstanceDescriptor, SourceDescriptor

from arc_stroker import stroke_compatible
import unicodedata

FAMILY = "Arclight"
VERSION = "1.000"
REPO_URL = "https://github.com/q78717/font-arclight"
COPYRIGHT = f"Copyright 2026 The {FAMILY} Project Authors ({REPO_URL})"
SCALE, BASELINE, UPM = 6.4, 130, 1000
SIDE, SPACE = 46, 300   # sidebearing and word-space, in font units

# ---------------------------------------------------------------- glyph source
G = {
"A":["M10,130 L10,58 A40,40 0 0 1 90,58 L90,130 M10,92 L90,92",105],
"B":["M10,20 L10,130 M10,20 A27.5,27.5 0 0 1 10,75 M10,75 A27.5,27.5 0 0 1 10,130",90],
"C":["M82,43 A45,45 0 1 0 82,107",105],
"D":["M10,20 L10,130 M10,20 A40,55 0 0 1 10,130",105],
"E":["M10,50 A30,30 0 0 1 40,20 L78,20 M10,50 L10,100 M10,100 A30,30 0 0 0 40,130 L78,130 M10,75 L62,75",95],
"F":["M10,50 A30,30 0 0 1 40,20 L78,20 M10,50 L10,130 M10,75 L62,75",90],
"G":["M82,43 A45,45 0 1 0 95,75 L60,75",108],
"H":["M10,20 L10,130 M90,20 L90,130 M10,75 L90,75",105],
"I":["M50,20 L50,130",65],
"J":["M75,20 L75,95 A32.5,32.5 0 0 1 10,95",95],
"K":["M10,20 L10,130 M85,22 C58,34 26,50 10,72 M10,78 C26,100 58,116 85,128",100],
"L":["M10,20 L10,100 A30,30 0 0 0 40,130 L82,130",95],
"M":["M10,130 L10,45 A20,20 0 0 1 50,45 L50,130 M50,45 A20,20 0 0 1 90,45 L90,130",105],
"N":["M10,20 L10,130 M90,20 L90,130 M10,32 C10,82 90,78 90,120",105],
"O":["M10,90 L10,60 A40,40 0 0 1 90,60 L90,90 A40,40 0 0 1 10,90 Z",105],
"P":["M10,20 L10,130 M10,20 A30,30 0 0 1 10,80",92],
"Q":["M10,90 L10,60 A40,40 0 0 1 90,60 L90,90 A40,40 0 0 1 10,90 Z M58,104 Q84,118 90,142",105],
"R":["M10,20 L10,130 M10,20 A30,30 0 0 1 10,80 M38,80 C58,96 74,112 86,130",100],
"S":["M69,29 A27,27 0 1 0 50,75 A27,27 0 1 1 31,121",95],
"T":["M50,20 L50,130 M14,20 L86,20",100],
"U":["M10,20 L10,90 A40,40 0 0 0 90,90 L90,20",105],
"V":["M12,20 C12,100 30,128 50,128 C70,128 88,100 88,20",102],
"W":["M8,20 L8,90 A21,21 0 0 0 50,90 A21,21 0 0 0 92,90 L92,20",108],
"X":["M15,20 C40,50 60,100 85,130 M85,20 C60,50 40,100 15,130",102],
"Y":["M15,20 C15,60 50,68 50,78 L50,130 M85,20 C85,60 50,68 50,78",102],
"Z":["M12,20 L80,20 Q40,62 12,130 L82,130",98],

"a":["M13,100 A32,30 0 1 1 77,100 A32,30 0 1 1 13,100 M77,70 L77,130",92],
"b":["M10,20 L10,130 M10,70 A30,30 0 0 1 10,130",88],
"c":["M68,74 A35,35 0 1 0 68,126",88],
"d":["M76,20 L76,130 M76,70 A30,30 0 0 0 76,130",92],
"e":["M10,100 L80,100 M80,100 A35,35 0 1 0 62,130",95],
"f":["M68,34 Q30,26 30,60 L30,130 M12,72 L58,72",72],
"g":["M13,100 A32,30 0 1 1 77,100 A32,30 0 1 1 13,100 M77,70 L77,146 Q77,170 46,170 Q26,170 18,160",92],
"h":["M10,20 L10,130 M10,100 A35,35 0 0 1 80,100 L80,130",92],
"i":["M45,130 L45,78 M40,52 A5,5 0 1 1 50,52 A5,5 0 1 1 40,52",60],
"j":["M50,78 L50,148 Q50,170 24,167 M40,52 A5,5 0 1 1 50,52 A5,5 0 1 1 40,52",62],
"k":["M10,20 L10,130 M75,72 C52,84 26,94 10,104 M10,100 C28,110 52,120 75,130",88],
"l":["M45,20 L45,130",60],
"m":["M10,70 L10,130 M10,100 A22.5,22.5 0 0 1 55,100 L55,130 M55,100 A22.5,22.5 0 0 1 100,100 L100,130",112],
"n":["M10,70 L10,130 M10,100 A35,35 0 0 1 80,100 L80,130",92],
"o":["M10,100 A35,35 0 1 1 80,100 A35,35 0 1 1 10,100",92],
"p":["M10,70 L10,170 M10,70 A30,30 0 0 1 10,130",88],
"q":["M76,70 L76,170 M76,70 A30,30 0 0 0 76,130",92],
"r":["M10,70 L10,130 M10,100 A30,30 0 0 1 60,79",72],
"s":["M59,74 A20,15 0 1 0 45,100 A20,15 0 1 1 31,126",82],
"t":["M45,36 L45,110 Q45,130 72,126 M16,70 L70,70",84],
"u":["M10,70 L10,100 A35,35 0 0 0 80,100 L80,70 M80,100 L80,130",92],
"v":["M12,70 C12,105 28,130 45,130 C62,130 78,105 78,70",90],
"w":["M8,70 L8,105 A19,19 0 0 0 46,105 A19,19 0 0 0 84,105 L84,70",96],
"x":["M12,72 C34,92 56,110 78,128 M78,72 C56,92 34,110 12,128",90],
"y":["M12,70 C12,108 28,126 46,126 M78,70 C78,120 76,156 42,170",90],
"z":["M12,70 L72,70 Q40,100 12,130 L74,130",86],

"0":["M20,90 L20,60 A30,40 0 0 1 80,60 L80,90 A30,40 0 0 1 20,90 Z",100],
"1":["M28,44 Q50,40 50,20 L50,130",80],
"2":["M14,52 A34,34 0 1 1 76,70 Q46,96 14,130 L84,130",100],
"3":["M16,42 A30,26 0 1 1 46,74 M46,74 A32,30 0 1 1 16,112",96],
"4":["M66,130 L66,26 Q30,70 14,98 L84,98",100],
"5":["M80,20 L28,20 L22,72 Q46,62 62,72 A33,33 0 1 1 20,118",100],
"6":["M18,98 A32,32 0 1 1 82,98 A32,32 0 1 1 18,98 M72,30 Q26,50 18,98",100],
"7":["M12,20 L86,20 Q54,70 44,130",96],
"8":["M24,50 A26,26 0 1 1 76,50 A26,26 0 1 1 24,50 M22,102 A28,28 0 1 1 78,102 A28,28 0 1 1 22,102",100],
"9":["M18,52 A32,32 0 1 1 82,52 A32,32 0 1 1 18,52 M82,52 Q74,100 28,120",100],

".":["M44,124 A6,6 0 1 1 56,124 A6,6 0 1 1 44,124",55],
",":["M56,120 Q56,142 42,150",55],
":":["M44,80 A6,6 0 1 1 56,80 A6,6 0 1 1 44,80 M44,124 A6,6 0 1 1 56,124 A6,6 0 1 1 44,124",55],
";":["M44,80 A6,6 0 1 1 56,80 A6,6 0 1 1 44,80 M56,120 Q56,142 42,150",55],
"!":["M50,20 L50,96 M44,124 A6,6 0 1 1 56,124 A6,6 0 1 1 44,124",55],
"?":["M18,46 A30,30 0 1 1 50,80 L50,96 M44,124 A6,6 0 1 1 56,124 A6,6 0 1 1 44,124",92],
"-":["M18,78 L72,78",90],
"\u2013":["M12,78 L88,78",100],
"\u2014":["M6,78 L112,78",120],
"_":["M8,146 L92,146",100],
"'":["M50,20 L50,50",45],
"\"":["M36,20 L36,50 M64,20 L64,50",70],
"/":["M20,136 C40,100 60,54 78,16",90],
"\\":["M20,16 C40,54 60,100 78,136",90],
"(":["M62,20 A55,55 0 0 0 62,130",70],
")":["M38,20 A55,55 0 0 1 38,130",70],
"[":["M66,20 L48,20 A22,22 0 0 0 36,42 L36,108 A22,22 0 0 0 48,130 L66,130",70],
"]":["M34,20 L52,20 A22,22 0 0 1 64,42 L64,108 A22,22 0 0 1 52,130 L34,130",70],
"+":["M50,48 L50,108 M20,78 L80,78",100],
"=":["M20,62 L80,62 M20,94 L80,94",100],
"*":["M50,18 L50,74 M26,32 L74,60 M26,60 L74,32",100],
"#":["M34,26 L26,124 M70,26 L62,124 M14,56 L82,56 M12,94 L80,94",100],
"&":["M88,130 C40,130 12,112 12,84 C12,58 62,50 62,36 A18,18 0 0 0 26,38 C26,72 62,104 88,66",110],
"@":["M66,102 A22,22 0 1 1 66,86 L66,110 A45,45 0 1 0 40,128",115],
"%":["M22,32 A13,13 0 1 1 22,58 A13,13 0 1 1 22,32 M78,92 A13,13 0 1 1 78,118 A13,13 0 1 1 78,92 M18,132 C38,96 62,52 82,18",112],
"$":["M69,44 A22,22 0 1 0 50,80 A22,22 0 1 1 31,116 M50,18 L50,142",95],
"<":["M76,32 C40,50 24,68 22,76 C24,86 40,104 76,122",100],
">":["M24,32 C60,50 76,68 78,76 C76,86 60,104 24,122",100],
" ":["",60],

# ---- GF Latin Core: ASCII rest, Latin-1 and Latin Extended-A
"^":["M24,70 L50,30 L76,70",100],
"{":["M66,20 Q46,20 46,40 L46,62 Q46,75 32,75 Q46,75 46,88 L46,110 Q46,130 66,130",70],
"}":["M34,20 Q54,20 54,40 L54,62 Q54,75 68,75 Q54,75 54,88 L54,110 Q54,130 34,130",70],
"|":["M50,10 L50,150",60],
"~":["M18,82 C26,66 38,66 50,76 C62,86 74,86 82,70",100],
"\u00A1":["M44,76 A6,6 0 1 1 56,76 A6,6 0 1 1 44,76 M50,104 L50,170",55],
"\u00BF":["M82,144 A30,30 0 1 1 50,110 L50,94 M44,66 A6,6 0 1 1 56,66 A6,6 0 1 1 44,66",92],
"\u00A2":["M68,74 A35,35 0 1 0 68,126 M46,56 L46,144",88],
"\u00A3":["M78,36 A24,24 0 0 0 32,44 L32,112 Q32,124 18,130 L84,130 M14,80 L64,80",95],
"\u00A5":["M15,20 C15,60 50,68 50,78 L50,130 M85,20 C85,60 50,68 50,78 M24,92 L76,92 M24,110 L76,110",102],
"\u00A7":["M66,30 A16,13 0 1 0 50,56 A18,18 0 1 1 50,92 A18,18 0 1 1 50,56 M50,92 A16,13 0 1 1 34,118",100],
"\u00A9":["M10,75 A45,45 0 1 1 100,75 A45,45 0 1 1 10,75 M70,60 A21,21 0 1 0 70,90",120],
"\u00AE":["M10,75 A45,45 0 1 1 100,75 A45,45 0 1 1 10,75 M44,50 L44,100 M44,50 A12,12 0 0 1 44,74 M54,74 L68,100",120],
"\u00AA":["M26.5,35 A16,15 0 1 1 58.5,35 A16,15 0 1 1 26.5,35 M58.5,20 L58.5,50 M24,62 L62,62",85],
"\u00BA":["M25,35 A17.5,17.5 0 1 1 60,35 A17.5,17.5 0 1 1 25,35 M24,62 L62,62",85],
"\u00AB":["M46,52 L26,78 L46,104 M72,52 L52,78 L72,104",95],
"\u00BB":["M26,52 L46,78 L26,104 M52,52 L72,78 L52,104",95],
"\u2039":["M58,52 L38,78 L58,104",75],
"\u203A":["M38,52 L58,78 L38,104",75],
"\u00B0":["M38,36 A12,12 0 1 1 62,36 A12,12 0 1 1 38,36",75],
"\u00B6":["M62,20 L62,130 M80,20 L80,130 M80,20 L46,20 A22,22 0 0 0 46,64 L62,64",100],
"\u00B7":["M44,78 A6,6 0 1 1 56,78 A6,6 0 1 1 44,78",55],
"\u00D7":["M28,56 L72,100 M72,56 L28,100",100],
"\u00F7":["M20,78 L80,78 M44,52 A6,6 0 1 1 56,52 A6,6 0 1 1 44,52 M44,104 A6,6 0 1 1 56,104 A6,6 0 1 1 44,104",100],
"\u2212":["M20,78 L80,78",100],
"\u00C6":["M10,130 L10,60 A40,40 0 0 1 50,20 L118,20 M50,20 L50,130 L118,130 M10,92 L50,92 M50,75 L104,75",128],
"\u00E6":["M13,100 A32,30 0 1 1 77,100 A32,30 0 1 1 13,100 M77,70 L77,130 M77,100 L140,100 A31.5,31.5 0 1 0 124,127.5",150],
"\u00D0":["M20,20 L20,130 M20,20 A40,55 0 0 1 20,130 M4,75 L40,75",115],
"\u00F0":["M10,100 A35,35 0 1 1 80,100 A35,35 0 1 1 10,100 M80,100 Q80,48 36,22 M36,48 L76,28",92],
"\u0111":["M76,20 L76,130 M76,70 A30,30 0 0 0 76,130 M54,36 L96,36",100],
"\u00D8":["M10,90 L10,60 A40,40 0 0 1 90,60 L90,90 A40,40 0 0 1 10,90 Z M14,136 L86,14",105],
"\u00F8":["M10,100 A35,35 0 1 1 80,100 A35,35 0 1 1 10,100 M8,138 L82,62",92],
"\u00DE":["M10,20 L10,130 M10,42 A30,30 0 0 1 10,102",92],
"\u00FE":["M10,20 L10,170 M10,70 A30,30 0 0 1 10,130",88],
"\u00DF":["M10,130 L10,48 A26,28 0 0 1 62,48 C62,62 52,70 40,74 C66,76 82,88 82,104 C82,124 64,132 42,128",92],
"\u1E9E":["M10,130 L10,52 A32,32 0 0 1 74,52 L46,74 C74,74 90,88 90,104 C90,124 72,132 48,128",100],
"\u0126":["M10,20 L10,130 M90,20 L90,130 M10,75 L90,75 M0,42 L100,42",115],
"\u0127":["M10,20 L10,130 M10,100 A35,35 0 0 1 80,100 L80,130 M-4,40 L36,40",92],
"\u0131":["M45,130 L45,70",60],
"\u0237":["M50,70 L50,148 Q50,170 24,167",62],
"\u0141":["M18,20 L18,100 A30,30 0 0 0 48,130 L90,130 M2,84 L40,60",100],
"\u0142":["M45,20 L45,130 M28,86 L62,64",70],
"\u0152":["M70,20 L50,20 A40,40 0 0 0 10,60 L10,90 A40,40 0 0 0 50,130 L70,130 M70,20 L70,130 M70,20 L124,20 M70,130 L124,130 M70,75 L110,75",135],
"\u0153":["M10,100 A35,35 0 1 1 80,100 A35,35 0 1 1 10,100 M80,100 L144,100 A32,32 0 1 0 127.5,128",154],
"\u010F":["M76,20 L76,130 M76,70 A30,30 0 0 0 76,130 M94,20 L90,40",105],
"\u013E":["M45,20 L45,130 M63,20 L59,40",75],
"\u0165":["M45,36 L45,110 Q45,130 72,126 M16,70 L70,70 M62,24 L58,44",84],
"\u013D":["M10,20 L10,100 A30,30 0 0 0 40,130 L82,130 M30,20 L26,40",95],
"\u2018":["M44,50 Q44,28 58,20",50],
"\u2019":["M56,20 Q56,42 42,50",50],
"\u201A":["M56,120 Q56,142 42,150",55],
"\u201C":["M34,50 Q34,28 48,20 M60,50 Q60,28 74,20",85],
"\u201D":["M46,20 Q46,42 32,50 M72,20 Q72,42 58,50",85],
"\u201E":["M46,120 Q46,142 32,150 M72,120 Q72,142 58,150",85],
"\u2022":["M48,78 A2,2 0 1 1 52,78 A2,2 0 1 1 48,78 M45,78 A5,5 0 1 1 55,78 A5,5 0 1 1 45,78 M42,78 A8,8 0 1 1 58,78 A8,8 0 1 1 42,78",70],
"\u2026":["M16,124 A6,6 0 1 1 28,124 A6,6 0 1 1 16,124 M54,124 A6,6 0 1 1 66,124 A6,6 0 1 1 54,124 M92,124 A6,6 0 1 1 104,124 A6,6 0 1 1 92,124",120],
"\u20AC":["M90,43 A45,45 0 1 0 90,107 M6,64 L62,64 M6,88 L62,88",110],
"\u2122":["M8,20 L44,20 M26,20 L26,52 M54,52 L54,29 A9,9 0 0 1 72,29 L72,52 M72,29 A9,9 0 0 1 90,29 L90,52",110],
}

# Combining marks: skeletons centred on x = 0, drawn at the lowercase position
# (above the x-height, bottom near y 59). Capitals and ascenders use the same mark
# moved up by CASE_RAISE. kind: where the mark attaches (anchor name).
MARKS = {
    "\u0300": ("M5,59 L-5,47", "top"),                                   # grave
    "\u0301": ("M-5,59 L5,47", "top"),                                   # acute
    "\u0302": ("M-10,59 L0,48 L10,59", "top"),                           # circumflex
    "\u0303": ("M-12,56 C-8,48 -4,48 0,52 C4,56 8,56 12,48", "top"),      # tilde
    "\u0304": ("M-11,54 L11,54", "top"),                                 # macron
    "\u0306": ("M-10,48 A10,10 0 0 0 10,48", "top"),                     # breve
    "\u0307": ("M-5,53 A5,5 0 1 1 5,53 A5,5 0 1 1 -5,53", "top"),         # dot above
    "\u0308": ("M-14,53 A5,5 0 1 1 -4,53 A5,5 0 1 1 -14,53 "
               "M4,53 A5,5 0 1 1 14,53 A5,5 0 1 1 4,53", "top"),         # dieresis
    "\u030A": ("M-6,52 A6,6 0 1 1 6,52 A6,6 0 1 1 -6,52", "top"),         # ring
    "\u030B": ("M-10,59 L-2,47 M3,59 L11,47", "top"),                    # double acute
    "\u030C": ("M-10,48 L0,59 L10,48", "top"),                           # caron
    "\u0312": ("M2,47 Q-5,52 -3,60", "top"),                             # turned comma above (g)
    "\u0326": ("M2,140 Q2,154 -7,160", "bottom"),                        # comma below
    "\u0327": ("M0,131 L-2,141 Q10,141 10,149 Q10,158 -7,157", "bottom"), # cedilla
    "\u0328": ("M0,130 Q-9,140 -5,150 Q-1,158 9,154", "ogonek"),          # ogonek
}
MARK_Y = 60                          # SVG y of the bottom of the mark skeletons above
LC_TOP = 56                          # SVG y top marks are moved to (lowercase position)
CASE_RAISE = round(52 * SCALE)       # font units a mark moves up over capitals and ascenders

# Spacing accents are the combining mark with sidebearings.
SPACING = {
    "`": "\u0300", "\u00B4": "\u0301", "\u02C6": "\u0302", "\u02DC": "\u0303",
    "\u00AF": "\u0304", "\u02D8": "\u0306", "\u02D9": "\u0307", "\u00A8": "\u0308",
    "\u02DA": "\u030A", "\u02DD": "\u030B", "\u02C7": "\u030C", "\u00B8": "\u0327",
    "\u02DB": "\u0328",
}

# Accented letters, built from components (base letter + combining mark). The vertical
# caron of d l t L is drawn into those glyphs in G instead.
COPIES = {"\u0110": "\u00D0"}       # Dcroat is drawn exactly like Eth
ASCENDERS = set("bdfhklt")            # lowercase letters whose top marks sit at cap height
OGONEK_X = {"A": 90, "a": 77, "E": 72, "e": 58, "I": 50, "i": 45, "\u0131": 45, "U": 62, "u": 80}   # SVG x
# ď ľ ť Ľ are drawn with their vertical caron (in G), so they are not built as composites.
DRAWN_CARON = {0x010F, 0x013D, 0x013E, 0x0165}


def glyph_name(ch):
    return NAMES.get(ch) or accent_glyph_name(ord(ch))


NAMES = {  # unicode char -> glyph name
    # marks and dotless j under the names the shared accent rules (font_tools.accents) use
    "\u0326": "commaaccentcomb", "\u0312": "commaturnedabovecomb", "\u0328": "ogonekcomb", "\u0237": "dotlessj",
    **{c: c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"},
    "0":"zero","1":"one","2":"two","3":"three","4":"four","5":"five","6":"six",
    "7":"seven","8":"eight","9":"nine",".":"period",",":"comma",":":"colon",
    ";":"semicolon","!":"exclam","?":"question","-":"hyphen","\u2013":"endash",
    "\u2014":"emdash","_":"underscore","'":"quotesingle","\"":"quotedbl",
    "/":"slash","\\":"backslash","(":"parenleft",")":"parenright",
    "[":"bracketleft","]":"bracketright","+":"plus","=":"equal","*":"asterisk",
    "#":"numbersign","&":"ampersand","@":"at","%":"percent","$":"dollar",
    "<":"less",">":"greater"," ":"space",
}

WEIGHTS = [  # style name, stroke width (design units), usWeightClass
    ("Light",   5.0, 300),
    ("Regular", 7.5, 400),
    ("Bold",   12.0, 700),
]
UNDERLINE = round(7.5 * SCALE)   # the Regular stroke width, in font units

# Outline cleanup (Google Fonts outline checks)
CONIC_TOL = 2.0         # conic -> quadratic tolerance; gives 45-degree pieces on round caps and joins
TINY = 3.0              # segments shorter than this are overlap debris and are dropped
ZONES = (0, 384, 704, -256)   # baseline, x-height, cap height, descender
SNAP = 2                # points this close to a zone are moved onto it

# Profile-based kerning (same method as Vektra): tighten pairs whose closest approach
# is wider than two sidebearings; never loosen.
KERN_ROWS_STEP = 8
KERN_WINDOW = 32
KERN_FACTOR = 0.72
KERN_MAX = 160
KERN_MIN = 12
KERN_TARGET = 2 * SIDE


def stroke(d, stroke_w, tol=CONIC_TOL):
    """Expand a monoline SVG path into a filled, overlap-free pathops.Path."""
    path = pathops.Path()
    tp = TransformPen(path.getPen(), (SCALE, 0, 0, -SCALE, 0, BASELINE * SCALE))
    parse_path(d, tp)
    path.stroke(stroke_w * SCALE, pathops.LineCap.ROUND_CAP,
                pathops.LineJoin.ROUND_JOIN, 4)
    path.convertConicsToQuads(tol)
    path.simplify(fix_winding=True, keep_starting_points=False)
    return path


def _snap(pt):
    if pt is None:                             # implied on-curve end of an all-off-curve contour
        return None
    x, y = round(pt[0]), round(pt[1])
    for z in ZONES:
        if 0 < abs(y - z) <= SNAP:
            y = z
            break
    return (x, y)


def clean_contours(path, level=2):
    """Rounded contours [(start, [(op, pts), ...]), ...] with zone snapping (level >= 0),
    debris removed (level >= 1) and short pieces merged (level >= 2)."""
    rp = RecordingPen()
    path.draw(rp)
    contours, cur = [], None
    for op, pts in rp.value:
        if op == "moveTo":
            cur = [_snap(pts[0]), []]
        elif op in ("lineTo", "qCurveTo"):
            if cur is None:                    # dots: one all-off-curve quadratic contour, no moveTo
                cur = [None, []]
            if op == "qCurveTo" and len(pts) > 2 and pts[-1] is not None:
                # spell out the implied on-curve midpoints so they get snapped and merged too
                for i, c in enumerate(pts[:-1]):
                    nxt = pts[-1] if i == len(pts) - 2 else ((c[0] + pts[i + 1][0]) / 2, (c[1] + pts[i + 1][1]) / 2)
                    cur[1].append((op, [_snap(c), _snap(nxt)]))
            else:
                cur[1].append((op, [_snap(q) for q in pts]))
        elif op in ("closePath", "endPath"):
            contours.append(cur)
            cur = None
    out = []
    for start, segs in contours:
        if start is None:
            out.append((None, segs))
            continue
        kept, here = [], start
        for op, pts in segs:
            end = pts[-1]
            if level >= 1 and math.dist(end, here) < TINY and all(math.dist(q, here) < TINY for q in pts):
                continue                       # debris: skip, the next piece starts from `here`
            kept.append((op, pts))
            here = end
        while level >= 1 and kept and kept[-1][0] == "lineTo" and math.dist(kept[-1][1][-1], start) < TINY:
            kept.pop()                         # closing line does the same job
        if level >= 2:
            kept = merge_quads(start, kept)
            kept = [(op, [_snap(q) for q in pts]) for op, pts in kept]   # merged controls too
            kept = merge_lines(start, kept)
            if len(kept) >= 3 and kept[0][0] == "lineTo" and _colinear(kept[-1][1][-1], start, kept[0][1][0]):
                start, kept = kept[0][1][0], kept[1:]
        if len(kept) >= 2:
            out.append((start, kept))
    return out


def _colinear(a, b, c):
    """b lies on the straight run from a to c (within half a unit, same direction)."""
    ab, bc = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
    if ab[0] * bc[0] + ab[1] * bc[1] <= 0:
        return False
    L = math.dist(a, c)
    return L > 0 and abs((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / L < 0.5


def merge_lines(start, segs):
    """Join consecutive straight segments that run in one line."""
    out, here = [], start
    for op, pts in segs:
        if out and op == "lineTo" and out[-1][0] == "lineTo" and _colinear(out[-1][2], out[-1][1][0], pts[0]):
            out[-1][1] = pts
        else:
            out.append([op, pts, here])
        here = pts[-1]
    return [(op, pts) for op, pts, _ in out]


def _quad(p0, c, p1, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * c[0] + t * t * p1[0], u * u * p0[1] + 2 * u * t * c[1] + t * t * p1[1])


def _intersect(p, d, q, e):
    den = d[0] * e[1] - d[1] * e[0]
    if abs(den) < 1e-9:
        return None
    s = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
    return (p[0] + s * d[0], p[1] + s * d[1])


MERGE_TOL = 1.0   # font units a merged quadratic may stray from the two it replaces


def merge_quads(start, segs):
    """Replace two consecutive single-control quadratics with one where that stays within
    MERGE_TOL: fewer, longer curve pieces on the round caps and joins."""
    segs = [list(s) for s in segs]
    changed = True
    while changed:
        changed = False
        here, i = start, 0
        while i < len(segs) - 1:
            (op1, a), (op2, b) = segs[i], segs[i + 1]
            if op1 == op2 == "qCurveTo" and len(a) == 2 and len(b) == 2:
                p0, c1, p1, c2, p2 = here, a[0], a[1], b[0], b[1]
                c = _intersect(p0, (c1[0] - p0[0], c1[1] - p0[1]), p2, (c2[0] - p2[0], c2[1] - p2[1]))
                if c is not None:
                    c = (round(c[0]), round(c[1]))
                    old = [_quad(p0, c1, p1, k / 8) for k in range(9)] + [_quad(p1, c2, p2, k / 8) for k in range(9)]
                    new = [_quad(p0, c, p2, k / 32) for k in range(33)]
                    if max(min(math.dist(o, n) for n in new) for o in old) <= MERGE_TOL:
                        segs[i:i + 2] = [["qCurveTo", [c, p2]]]
                        changed = True
                        continue
            here = segs[i][1][-1]
            i += 1
    return [tuple(s) for s in segs]


def _points(start, segs):
    return [p for p in [start] + [q for _, pts in segs for q in pts] if p is not None]


def shift(contours, dx):
    mv = lambda p: None if p is None else (p[0] + dx, p[1])  # noqa: E731
    return [(mv(s), [(op, [mv(q) for q in pts]) for op, pts in segs]) for s, segs in contours]


DRIFT_FACTOR = 3.0   # a cleanup may move at most this many times the area plain rounding moves


def _area(path):
    ap = AreaPen()
    path.draw(ap)
    return abs(ap.value)


def _to_path(contours):
    path = pathops.Path()
    draw_contours(path.getPen(), contours)
    return path


def safe_clean(path, name=""):
    """The strongest cleanup whose result still covers the same ink as `path`.
    Merging can go wrong on self-touching contours (Bold e), so each level is compared
    with a boolean XOR against the raw outline. Level 0 (rounding and zone snapping) is
    the yardstick: a stronger level may move at most DRIFT_FACTOR times as much area."""
    def drift(contours):
        return _area(pathops.op(path, _to_path(contours), pathops.PathOp.XOR))

    base = clean_contours(path, 0)
    allowed = DRIFT_FACTOR * max(drift(base), 1.0)
    for level in (2, 1):
        contours = clean_contours(path, level)
        d = drift(contours)
        if d <= allowed:
            return contours
        print(f"  {name}: cleanup level {level} moves {d:.0f} units² (limit {allowed:.0f}), using a lighter one")
    return base


REF_TOL = 0.25   # the original build's conic tolerance; spacing is measured on that outline


def build_glyph(d, stroke_w, name=""):
    """Returns (contours, advance). Spacing comes from the outline the original FontBuilder
    build made: advance = ink width + 2 * SIDE, and the control-point box starts SIDE units
    from the origin (that build wrote hmtx lsb = SIDE, which is where renderers drew it)."""
    ref = stroke(d, stroke_w, REF_TOL)
    x_min, _, x_max, _ = ref.bounds
    rp = RecordingPen()
    ref.draw(rp)
    ctl_min = min(round(q[0]) for _, pts in rp.value for q in pts if q is not None)
    path = stroke(d, stroke_w)
    # The coarser conic tolerance can trip pathops' overlap removal (Bold e filled its
    # counter); fall back to the fine outline when the two disagree.
    if _area(pathops.op(path, ref, pathops.PathOp.XOR)) > 0.005 * _area(ref):
        print(f"  {name}: coarse outline disagrees with the fine one, using the fine one")
        path = ref
    dx = SIDE - ctl_min
    return shift(safe_clean(path, name), dx), round(x_max - x_min + 2 * SIDE), dx


def draw_contours(pen, contours):
    for start, segs in contours:
        if start is not None:
            pen.moveTo(start)
        for op, pts in segs:
            getattr(pen, op)(*pts)
        pen.closePath()


def profile(contours, rows):
    """Leftmost and rightmost ink per scanline, widened over KERN_WINDOW."""
    polylines = flatten(lambda pen: draw_contours(pen, contours))
    return kern_profile(polylines, rows, KERN_WINDOW, KERN_ROWS_STEP)


def auto_kern(glyphs):
    """Tighten each pair toward KERN_TARGET (never loosen); pairs on base glyphs."""
    rows = np.arange(-300, 950, KERN_ROWS_STEP, dtype=float)
    prof = {n: (*profile(c, rows), adv) for n, (c, adv) in glyphs.items() if c}
    return kern_pairs(prof, KERN_TARGET, KERN_FACTOR, KERN_MAX, KERN_MIN, loosen=False)


def offset(contours, dx, dy):
    mv = lambda p: None if p is None else (p[0] + dx, p[1] + dy)  # noqa: E731
    return [(mv(s), [(op, [mv(q) for q in pts]) for op, pts in segs]) for s, segs in contours]


def ink_x(contours):
    xs = [p[0] for c in flatten(lambda pen: draw_contours(pen, contours)) for p in c]
    return min(xs), max(xs)


def vf_outline(d, stroke_w):
    """Interpolation-compatible outline of one skeleton, rounded and zone-snapped."""
    return [(_snap(st), [(op, [_snap(q) for q in pts]) for op, pts in segs])
            for st, segs in stroke_compatible(d, stroke_w, SCALE, BASELINE)]


def build_weight(stroke_w):
    """Every glyph of one weight. Returns a dict:
    glyphs      name -> (contours, advance); composites carry their resolved outline,
                which kerning and the vertical metrics measure
    components  name -> [(base glyph, dx, dy)] for glyphs written as components
    anchors     name -> [(anchor, x, y)]: top/bottom/ogonek on letters, _top etc. on marks
    unicodes, order, kern (glyphs kerned from their own outline), groups (base -> members)
    vf          name -> contours of the variable-font master for drawn glyphs and marks"""
    W = {"glyphs": {}, "components": {}, "anchors": {}, "unicodes": {}, "order": [],
         "kern": [], "groups": {}, "vf": {}}
    glyphs, comps, anchors = W["glyphs"], W["components"], W["anchors"]

    def add(name, ch, contours, adv):
        glyphs[name] = (contours, adv)
        W["order"].append(name)
        W["unicodes"][name] = [] if ch is None else [ord(ch), 0xA0] if ch == " " else [ord(ch)]

    def composite(name, ch, parts, adv):
        add(name, ch, [c for base, dx, dy in parts for c in offset(glyphs[base][0], dx, dy)], adv)
        comps[name] = parts

    shifts = {}
    for ch, (d, _) in G.items():
        name = glyph_name(ch)
        if d:
            contours, adv, shifts[name] = build_glyph(d, stroke_w, f"{name} {stroke_w}")
            W["vf"][name] = shift(vf_outline(d, stroke_w), shifts[name])
            W["kern"].append(name)
        else:
            contours, adv = [], SPACE
        add(name, ch, contours, adv)
    for ch, src in COPIES.items():
        composite(glyph_name(ch), ch, [(glyph_name(src), 0, 0)], glyphs[glyph_name(src)][1])

    mark_y = round((BASELINE - MARK_Y) * SCALE)
    lc_top = round((BASELINE - LC_TOP) * SCALE)
    for m, (d, kind) in MARKS.items():
        name = glyph_name(m)
        contours = safe_clean(stroke(d, stroke_w), f"{name} {stroke_w}")
        W["vf"][name] = vf_outline(d, stroke_w)
        if kind == "top":
            contours = offset(contours, 0, lc_top - mark_y)
            W["vf"][name] = offset(W["vf"][name], 0, lc_top - mark_y)
        add(name, m, contours, 0)
        anchors[name] = [("_" + kind, 0, lc_top if kind == "top" else 0)]
    for ch, m in SPACING.items():
        mark = glyph_name(m)
        x0, x1 = ink_x(glyphs[mark][0])
        composite(glyph_name(ch), ch, [(mark, round(SIDE - x0), 0)], round(x1 - x0 + 2 * SIDE))

    def letter_anchors(base):
        name = glyph_name(base)
        if name not in anchors:
            x0, x1 = ink_x(glyphs[name][0])
            cx = round((x0 + x1) / 2)
            top = lc_top + (CASE_RAISE if base.isupper() or base in ASCENDERS else 0)
            anchors[name] = [("top", cx, top), ("bottom", cx, 0)]
            if base in OGONEK_X:
                anchors[name].append(("ogonek", round(OGONEK_X[base] * SCALE + shifts[name]), 0))
        return dict((n, (x, y)) for n, x, y in anchors[name])

    # Which composites exist and what they are made of: font_tools.accents (shared rules).
    char_of = {glyph_name(m): m for m in MARKS} | {glyph_name(c): c for c in G}
    comb = {ord(m): glyph_name(m) for m in MARKS}
    kinds = {glyph_name(m): kind for m, (_, kind) in MARKS.items()}
    codepoints = [cp for cp in LATIN_CORE_COMPOSITES if cp not in DRAWN_CARON]
    for name, (cp, bname, parts) in latin_core_composites(comb, kinds, codepoints).items():
        ((mname, kind),) = parts
        bx, by = letter_anchors(char_of[bname])[kind]
        mx, my = {n: (x, y) for n, x, y in anchors[mname]}["_" + kind]
        composite(name, None if cp is None else chr(cp), [(bname, 0, 0), (mname, bx - mx, by - my)], glyphs[bname][1])
        W["groups"].setdefault(bname, [bname]).append(name)
    for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz\u0131\u0237":
        letter_anchors(c)          # so base + combining mark sequences position too
    return W


def vertical_metrics(weights):
    """Ink extents of every glyph in every weight (font_tools.metrics pads the line to 1.2 em)."""
    ys = [p[1] for W in weights.values() for contours, _ in W["glyphs"].values()
          for s, segs in contours for p in _points(s, segs)]
    return ink_extents(min(ys), max(ys))


def features():
    """languagesystem statements (without them ufo2ft registers mark only under DFLT,
    so Latin text gets no mark positioning) and the shared ccmp (font_tools.accents):
    dotless i/j/į before top marks, also after bottom marks. kern and mark come from
    ufo2ft's feature writers."""
    marks = {glyph_name(m): {"uni": ord(m), "kind": kind} for m, (_, kind) in MARKS.items()}
    return "languagesystem DFLT dflt;\nlanguagesystem latn dflt;\n\n" + accent_ccmp_fea(marks)


def draw_notdef(pen):
    for x0, y0, x1, y1, outer in ((60, 0, 500, 700, True), (110, 50, 450, 650, False)):
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]   # counter-clockwise outer ring
        if not outer:
            pts.reverse()
        pen.moveTo(pts[0])
        for p in pts[1:]:
            pen.lineTo(p)
        pen.closePath()


def write_ufo(style, stroke_w, weight_class, W, metrics, ufo_dir, variable=False):
    asc, desc = metrics
    ufo = ufoLib2.Font()
    info = ufo.info
    set_font_info(info, family=FAMILY, style=style, version=VERSION, repo="font-arclight", vendor="ARCL", weight=weight_class, wws=False)
    info.openTypeNameDescription = "Monoline arc typeface: every glyph is one stroked centre line."
    info.unitsPerEm = UPM
    apply_vertical_metrics(info, asc, desc, UPM)
    info.xHeight, info.capHeight = 384, 704
    info.postscriptUnderlineThickness = UNDERLINE   # one value for the family (opentype/family/underline_thickness)
    info.postscriptIsFixedPitch = False

    order = [".notdef"] + W["order"]
    g = ufo.newGlyph(".notdef")
    g.width = 600
    draw_notdef(g.getPen())
    marks = {glyph_name(m) for m in MARKS}
    for name in W["order"]:
        contours, adv = W["glyphs"][name]
        g = ufo.newGlyph(name)
        g.unicodes = W["unicodes"][name]
        g.width = adv
        if name in W["components"]:
            for base, dx, dy in W["components"][name]:
                g.components.append(Component(base, Transform(1, 0, 0, 1, dx, dy)))
        else:
            draw_contours(g.getPen(), W["vf"].get(name, contours) if variable else contours)
        for an, x, y in W["anchors"].get(name, []):
            g.anchors.append(Anchor(x, y, an))
    ufo.lib["public.glyphOrder"] = order
    ufo.lib["public.openTypeMeta"] = {"dlng": ["Latn"], "slng": ["Latn"]}
    ufo.lib["public.openTypeCategories"] = {n: "mark" if n in marks else "base" for n in W["order"]}
    ufo.features.text = features()
    # Accented letters kern like their base letter: one group per base, pairs on the base.
    plist, kerning = group_kerning(auto_kern({n: W["glyphs"][n] for n in W["kern"]}), W["groups"])
    for g, members in plist.items():
        ufo.groups[g] = members
    for pair, v in kerning.items():
        ufo.kerning[pair] = v

    path = os.path.join(ufo_dir, f"{FAMILY}-{style}.ufo")
    if os.path.exists(path):
        shutil.rmtree(path)
    ufo.save(path)
    print(f"{path}: {len(order)} glyphs, {len(ufo.kerning)} kern pairs")
    return path


# Named instances of the variable font (fvar): every Google Fonts weight in 300-700.
VF_INSTANCES = [("Light", 300), ("Regular", 400), ("Medium", 500), ("SemiBold", 600), ("Bold", 700)]


def check_compatible(weights):
    """Every variable master must have the same contours, segment types and components per glyph."""
    def sig(W, name):
        if name in W["components"]:
            return ("components", tuple(b for b, _, _ in W["components"][name]))
        return tuple(tuple(op for op, _ in segs) for _, segs in W["vf"].get(name, W["glyphs"][name][0]))
    bad = [n for n in next(iter(weights.values()))["order"]
           if len({sig(W, n) for W in weights.values()}) > 1]
    if bad:
        raise SystemExit(f"variable masters are not compatible: {', '.join(bad)}")


def write_designspace(vf_dir):
    """sources/Arclight.designspace next to the variable masters: wght 300-700, default Regular."""
    doc = DesignSpaceDocument()
    weights = [wc for _, _, wc in WEIGHTS]
    doc.addAxis(AxisDescriptor(tag="wght", name="Weight", minimum=min(weights), default=400, maximum=max(weights)))
    rel = os.path.relpath(vf_dir, os.path.dirname(vf_dir))
    for style, _, wc in WEIGHTS:
        doc.addSource(SourceDescriptor(filename=f"{rel}/{FAMILY}-{style}.ufo", familyName=FAMILY,
                                       styleName=style, location={"Weight": wc}))
    for style, wc in VF_INSTANCES:
        doc.addInstance(InstanceDescriptor(familyName=FAMILY, styleName=style, location={"Weight": wc}))
    path = os.path.join(os.path.dirname(vf_dir), f"{FAMILY}.designspace")
    doc.write(path)
    print(f"{path}: wght {min(weights)}-{max(weights)}, {len(VF_INSTANCES)} instances")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ufo", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "ufo"))
    ap.add_argument("--vf-ufo", help="also write the variable-font masters (and the designspace beside them)")
    a = ap.parse_args()
    os.makedirs(a.ufo, exist_ok=True)
    weights = {style: build_weight(w) for style, w, _ in WEIGHTS}
    metrics = vertical_metrics(weights)
    for style, w, wc in WEIGHTS:
        write_ufo(style, w, wc, weights[style], metrics, a.ufo)
    if a.vf_ufo:
        check_compatible(weights)
        os.makedirs(a.vf_ufo, exist_ok=True)
        for style, w, wc in WEIGHTS:
            write_ufo(style, w, wc, weights[style], metrics, a.vf_ufo, variable=True)
        write_designspace(a.vf_ufo)
