"""Interpolation-compatible stroking for Arclight's variable build.

pathops strokes each weight separately and then removes overlaps, so Light,
Regular and Bold end up with different point structures and cannot be
interpolated. This stroker gives every stroke width the same structure:

- the skeleton is split into pieces whose number depends only on the
  skeleton (its length and how much it turns), never on the stroke width;
- each piece is offset to both sides by half the stroke width; a curved
  piece becomes one quadratic whose control point is where the offset
  tangents cross (offsetting keeps tangent directions);
- corners get a round join on their outer side (quadratics of at most 45
  degrees) and a straight connection on the inner side; open strokes get
  round caps (four 45-degree quadratics);
- contour direction comes from the skeleton: open strokes and the outer
  side of closed loops run counter-clockwise (PostScript order), the inner
  side of closed loops clockwise.

Overlaps are kept (inner corners, dots where the stroke is wider than the
hole); variable fonts allow them, and static instances get them removed.
Output: contours as [(start, [("lineTo", [p]) | ("qCurveTo", [c, p]), ...]), ...]
in font units, y up, matching the build script's contour format.
"""
import math

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

MAX_TURN = math.radians(15)   # most a curved piece may turn (offset error ~0.4 units)
MAX_LEN = 80.0                # longest curved piece, font units
CORNER = math.radians(2)      # smaller turns between pieces are smooth (no join)
JOIN_STEP = math.radians(45)  # largest round-join / cap quadratic


# ------------------------------------------------------------------ geometry
def _sub(a, b): return (a[0] - b[0], a[1] - b[1])
def _add(a, b): return (a[0] + b[0], a[1] + b[1])
def _mul(a, k): return (a[0] * k, a[1] * k)
def _len(a): return math.hypot(a[0], a[1])


def _unit(a):
    n = _len(a)
    return (a[0] / n, a[1] / n) if n > 1e-12 else (1.0, 0.0)


def _left(t):            # left normal of a unit tangent (y up)
    return (-t[1], t[0])


def _angle(t0, t1):       # signed turn from t0 to t1
    return math.atan2(t0[0] * t1[1] - t0[1] * t1[0], t0[0] * t1[0] + t0[1] * t1[1])


def _cross_point(p0, d0, p1, d1):
    """Where the line p0 + s d0 meets p1 - u d1; None when (nearly) parallel."""
    den = d0[0] * d1[1] - d0[1] * d1[0]
    if abs(den) < 1e-9:
        return None
    w = _sub(p1, p0)
    s = (w[0] * d1[1] - w[1] * d1[0]) / den
    return _add(p0, _mul(d0, s))


# ------------------------------------------------------------------ skeleton
def _bezier(pts, t):
    n = len(pts) - 1
    if n == 1:
        (a, b) = pts
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), _unit(_sub(b, a))
    if n == 2:
        a, b, c = pts
        u = 1 - t
        p = (u * u * a[0] + 2 * u * t * b[0] + t * t * c[0], u * u * a[1] + 2 * u * t * b[1] + t * t * c[1])
        d = (2 * u * (b[0] - a[0]) + 2 * t * (c[0] - b[0]), 2 * u * (b[1] - a[1]) + 2 * t * (c[1] - b[1]))
        if _len(d) < 1e-9:
            d = _sub(c, a)
        return p, _unit(d)
    a, b, c, e = pts
    u = 1 - t
    p = tuple(u ** 3 * a[i] + 3 * u * u * t * b[i] + 3 * u * t * t * c[i] + t ** 3 * e[i] for i in range(2))
    d = tuple(3 * u * u * (b[i] - a[i]) + 6 * u * t * (c[i] - b[i]) + 3 * t * t * (e[i] - c[i]) for i in range(2))
    if _len(d) < 1e-9:
        d = _sub(e, a)
    return p, _unit(d)


def _pieces(seg):
    """Split one skeleton segment into (p0, t0, p1, t1, curved) pieces."""
    if len(seg) == 2:
        p0, p1 = seg
        t = _unit(_sub(p1, p0))
        return [(p0, t, p1, t, False)]
    # measure the curve on a fine sample (skeleton only)
    fine = [_bezier(seg, i / 64) for i in range(65)]
    length = sum(_len(_sub(fine[i + 1][0], fine[i][0])) for i in range(64))
    turn = sum(abs(_angle(fine[i][1], fine[i + 1][1])) for i in range(64))
    n = max(1, math.ceil(length / MAX_LEN), math.ceil(turn / MAX_TURN))
    out = []
    for k in range(n):
        p0, t0 = _bezier(seg, k / n)
        p1, t1 = _bezier(seg, (k + 1) / n)
        out.append((p0, t0, p1, t1, abs(_angle(t0, t1)) > 1e-4))
    return out


def skeleton_subpaths(d, scale, baseline):
    """[(pieces, closed)] for an SVG path, in font units (y up)."""
    rp = RecordingPen()
    parse_path(d, TransformPen(rp, (scale, 0, 0, -scale, 0, baseline * scale)))
    subs, segs, cur, start = [], [], None, None
    for op, args in rp.value:
        if op == "moveTo":
            if segs:
                subs.append((segs, False))
            segs, cur, start = [], args[0], args[0]
        elif op == "lineTo":
            if _len(_sub(args[0], cur)) > 1e-6:
                segs.append((cur, args[0]))
            cur = args[0]
        elif op in ("curveTo", "qCurveTo"):
            segs.append((cur,) + tuple(args))
            cur = args[-1]
        elif op == "closePath":
            if _len(_sub(start, cur)) > 1e-6:
                segs.append((cur, start))
            subs.append((segs, True))
            segs, cur = [], start
        elif op == "endPath":
            if segs:
                subs.append((segs, False))
            segs = []
    if segs:
        closed = _len(_sub(segs[0][0], cur)) < 1e-6
        subs.append((segs, closed))
    out = []
    for segs, closed in subs:
        pieces = [pc for s in segs for pc in _pieces(s)]
        if not pieces:
            continue
        # Split at corners: each run between corners is stroked on its own with round
        # caps, and the caps overlapping at the corner make a round join. A loop with no
        # corner stays closed (two rings).
        corners = [i for i in range(1, len(pieces)) if abs(_angle(pieces[i - 1][3], pieces[i][1])) > CORNER]
        if closed and abs(_angle(pieces[-1][3], pieces[0][1])) <= CORNER and not corners:
            out.append((pieces, True))
            continue
        if closed and abs(_angle(pieces[-1][3], pieces[0][1])) <= CORNER and corners:
            k = corners[0]                      # start the run at a corner so the seam stays smooth
            pieces = pieces[k:] + pieces[:k]
            corners = [i for i in range(1, len(pieces)) if abs(_angle(pieces[i - 1][3], pieces[i][1])) > CORNER]
        bounds = [0] + corners + [len(pieces)]
        for a, b in zip(bounds, bounds[1:]):
            out.append((pieces[a:b], False))
    return out


# ------------------------------------------------------------------ offsetting
def _arc(center, r, n_from, n_to, ccw):
    """Round join / cap from center + r*n_from to center + r*n_to, as quadratics."""
    a0 = math.atan2(n_from[1], n_from[0])
    a1 = math.atan2(n_to[1], n_to[0])
    sweep = a1 - a0
    if ccw:
        while sweep <= 0:
            sweep += 2 * math.pi
    else:
        while sweep >= 0:
            sweep -= 2 * math.pi
    steps = max(1, math.ceil(abs(sweep) / JOIN_STEP - 1e-9))
    segs = []
    for k in range(steps):
        b0 = a0 + sweep * k / steps
        b1 = a0 + sweep * (k + 1) / steps
        mid = (b0 + b1) / 2
        rc = r / math.cos((b1 - b0) / 2)
        c = (center[0] + rc * math.cos(mid), center[1] + rc * math.sin(mid))
        p = (center[0] + r * math.cos(b1), center[1] + r * math.sin(b1))
        segs.append(("qCurveTo", [c, p]))
    return segs


def _side(pieces, h, closed):
    """One side of the stroke (h > 0: left), as a point and segment list, joins included."""
    start = None
    segs = []
    n = len(pieces)
    for i, (p0, t0, p1, t1, curved) in enumerate(pieces):
        a = _add(p0, _mul(_left(t0), h))
        b = _add(p1, _mul(_left(t1), h))
        if start is None:
            start = a
        if curved:
            c = _cross_point(a, t0, b, t1) or _mul(_add(a, b), 0.5)
            segs.append(("qCurveTo", [c, b]))
        else:
            segs.append(("lineTo", [b]))
        if i < n - 1 or closed:
            q0, nt = pieces[(i + 1) % n][0], pieces[(i + 1) % n][1]
            turn = _angle(t1, nt)
            if abs(turn) > CORNER:
                nxt = _add(q0, _mul(_left(nt), h))
                # outer side: left side when turning right (turn < 0), and the reverse
                outer = (turn < 0) == (h > 0)
                if outer:
                    segs += _arc(p1, abs(h), _mul(_left(t1), 1 if h > 0 else -1),
                                 _mul(_left(nt), 1 if h > 0 else -1), ccw=(h < 0))
                else:
                    segs.append(("lineTo", [nxt]))
    return start, segs


def _reverse(start, segs):
    """Reverse a contour given as start point + segments."""
    pts = [start] + [s[1][-1] for s in segs]
    out = []
    for k in range(len(segs) - 1, -1, -1):
        op, args = segs[k]
        dest = pts[k]
        out.append((op, [args[0], dest] if op == "qCurveTo" else [dest]))
    return pts[-1], out


def stroke_compatible(d, width, scale, baseline):
    """Contours of the stroked skeleton; same structure for every width."""
    h = width * scale / 2
    contours = []
    for pieces, closed in skeleton_subpaths(d, scale, baseline):
        if closed:
            # Skeleton loop direction decides which side is outer.
            pts = [pc[0] for pc in pieces]
            area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                       for i in range(len(pts)))
            ccw = area > 0
            right_start, right = _side(pieces, -h, True)
            left_start, left = _side(pieces, h, True)
            outer = (right_start, right) if ccw else _reverse(left_start, left)
            inner = _reverse(left_start, left) if ccw else (right_start, right)
            # outer runs counter-clockwise, inner clockwise
            contours.append(_close(*outer))
            contours.append(_close(*inner))
            continue
        # Open stroke: right side forward, end cap, left side back, start cap (counter-clockwise).
        r_start, right = _side(pieces, -h, False)
        l_start, left = _side(pieces, h, False)
        p_end, t_end = pieces[-1][2], pieces[-1][3]
        p_beg, t_beg = pieces[0][0], pieces[0][1]
        segs = list(right)
        segs += _arc(p_end, h, _mul(_left(t_end), -1), _left(t_end), ccw=True)
        back_start, back = _reverse(l_start, left)
        segs += back
        segs += _arc(p_beg, h, _left(t_beg), _mul(_left(t_beg), -1), ccw=True)
        contours.append(_close(r_start, segs))
    return contours


def _close(start, segs):
    """Drop a final segment that only returns to the start (closePath does that)."""
    if segs and segs[-1][0] == "lineTo" and _len(_sub(segs[-1][1][0], start)) < 1e-6:
        segs = segs[:-1]
    return start, segs
