"""Outline geometry: shapes you can combine with | (union), - (difference)
and & (intersection), plus a pass that rounds every corner.

Coordinates are font units, y pointing up.
"""

import math
import re

from pathops import Path, PathOp, op

BIG = 4000
EPS = 0.05


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def _mul(a, k):
    return (a[0] * k, a[1] * k)


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _norm(a):
    n = math.hypot(a[0], a[1])
    return (a[0] / n, a[1] / n)


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


# A segment is a tuple of points: (p0, p1) is a line, (p0, c1, c2, p3) a cubic.


def _split(seg, t):
    p0, c1, c2, p3 = seg
    a, b, c = _lerp(p0, c1, t), _lerp(c1, c2, t), _lerp(c2, p3, t)
    d, e = _lerp(a, b, t), _lerp(b, c, t)
    m = _lerp(d, e, t)
    return (p0, a, d, m), (m, e, c, p3)


def _point(seg, t):
    return _split(seg, t)[0][3]


def _seg_len(seg):
    if len(seg) == 2:
        return _dist(*seg)
    p0, c1, c2, p3 = seg
    return (_dist(p0, p3) + _dist(p0, c1) + _dist(c1, c2) + _dist(c2, p3)) / 2


def _tan_in(seg):
    """Unit direction of travel where the segment ends."""
    end = seg[-1]
    for p in reversed(seg[:-1]):
        if _dist(end, p) > 1e-6:
            return _norm(_sub(end, p))
    return (1, 0)


def _tan_out(seg):
    """Unit direction of travel where the segment starts."""
    start = seg[0]
    for p in seg[1:]:
        if _dist(start, p) > 1e-6:
            return _norm(_sub(p, start))
    return (1, 0)


def _t_at_distance(seg, d, from_end):
    """Parameter of the point on a cubic that lies d away from one end."""
    anchor = seg[3] if from_end else seg[0]
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        t = 1 - mid if from_end else mid
        if _dist(_point(seg, t), anchor) < d:
            lo = mid
        else:
            hi = mid
    return 1 - lo if from_end else lo


def _trim(seg, d_start, d_end):
    """Shorten a segment by d_start at its start and d_end at its end."""
    if len(seg) == 2:
        p0, p1 = seg
        u = _norm(_sub(p1, p0))
        return (_add(p0, _mul(u, d_start)), _sub(p1, _mul(u, d_end)))
    t0 = _t_at_distance(seg, d_start, False) if d_start > 0 else 0.0
    t1 = _t_at_distance(seg, d_end, True) if d_end > 0 else 1.0
    right = _split(seg, t0)[1] if t0 > 0 else seg
    if t1 < 1:
        right = _split(right, (t1 - t0) / (1 - t0))[0]
    return right


def _path_from_segs(contours):
    path = Path()
    pen = path.getPen()
    for segs in contours:
        if not segs:
            continue
        pen.moveTo(segs[0][0])
        for seg in segs:
            if len(seg) == 2:
                pen.lineTo(seg[1])
            else:
                pen.curveTo(seg[1], seg[2], seg[3])
        pen.closePath()
    return path


class Shape:
    def __init__(self, path=None):
        self.path = path if path is not None else Path()

    @classmethod
    def from_segs(cls, contours):
        return cls(_path_from_segs(contours))

    def _op(self, other, kind):
        return Shape(op(self.path, other.path, kind, fix_winding=True,
                        keep_starting_points=False, clockwise=False))

    def __or__(self, other):
        return self._op(other, PathOp.UNION)

    def __sub__(self, other):
        return self._op(other, PathOp.DIFFERENCE)

    def __and__(self, other):
        return self._op(other, PathOp.INTERSECTION)

    @property
    def bounds(self):
        return self.path.bounds

    def contours(self):
        """Closed contours as lists of segments, tidied up."""
        out = []
        segs = None
        start = cur = None

        def finish():
            nonlocal segs
            if segs is None:
                return
            if _dist(cur, start) > EPS:
                segs.append((cur, start))
            out.append(segs)
            segs = None

        for verb, pts in self.path.segments:
            if verb == "moveTo":
                finish()
                start = cur = pts[0]
                segs = []
            elif verb == "lineTo":
                segs.append((cur, pts[0]))
                cur = pts[0]
            elif verb == "curveTo":
                segs.append((cur, pts[0], pts[1], pts[2]))
                cur = pts[2]
            elif verb == "qCurveTo":
                # Several controls in a row have an implied point between each pair.
                controls, end = pts[:-1], pts[-1]
                for j, q in enumerate(controls):
                    p = end if j == len(controls) - 1 else _lerp(q, controls[j + 1], 0.5)
                    segs.append((cur, _lerp(cur, q, 2 / 3), _lerp(p, q, 2 / 3), p))
                    cur = p
            else:
                finish()
        finish()
        return [c for c in (_tidy(c) for c in out) if len(c) >= 2]

    def map(self, f):
        contours = [[tuple(f(p) for p in seg) for seg in c] for c in self.contours()]
        return Shape.from_segs(contours)

    def shift(self, dx, dy=0):
        return self.map(lambda p: (p[0] + dx, p[1] + dy))

    def flip_x(self, about):
        return self.map(lambda p: (2 * about - p[0], p[1])).clean()

    def rot180(self, cx, cy):
        return self.map(lambda p: (2 * cx - p[0], 2 * cy - p[1]))

    def clean(self):
        return self | Shape()


def _tidy(segs):
    """Drop zero-length segments and merge lines that continue straight on."""
    kept = []
    for seg in segs:
        if _seg_len(seg) < EPS:
            continue
        if kept and _dist(kept[-1][-1], seg[0]) > 0:
            seg = (kept[-1][-1],) + tuple(seg[1:])
        kept.append(seg)
    if len(kept) < 2:
        return kept
    if _dist(kept[-1][-1], kept[0][0]) > 0:
        kept[0] = (kept[-1][-1],) + tuple(kept[0][1:])

    merged = []
    for seg in kept:
        if merged and len(seg) == 2 and len(merged[-1]) == 2:
            a, b = merged[-1]
            u, v = _norm(_sub(b, a)), _norm(_sub(seg[1], seg[0]))
            if abs(u[0] * v[1] - u[1] * v[0]) < 1e-4 and u[0] * v[0] + u[1] * v[1] > 0:
                merged[-1] = (a, seg[1])
                continue
        merged.append(seg)
    if len(merged) > 2 and len(merged[0]) == 2 and len(merged[-1]) == 2:
        a, b = merged[-1]
        u, v = _norm(_sub(b, a)), _norm(_sub(merged[0][1], merged[0][0]))
        if abs(u[0] * v[1] - u[1] * v[0]) < 1e-4 and u[0] * v[0] + u[1] * v[1] > 0:
            merged[0] = (a, merged[0][1])
            merged.pop()
    return merged


def round_corners(shape, r, max_cut=2.5, min_angle=12):
    """Round every corner, inner and outer, with radius r.

    Very sharp corners would need a long cut, so the cut is capped at
    max_cut * r, which gives them a smaller radius. Joins that turn by
    less than min_angle degrees count as smooth and are left alone.
    """
    new = []
    for segs in shape.contours():
        n = len(segs)
        cut = [0.0] * n  # cut[i] belongs to the corner where segs[i] ends
        turn = [0.0] * n
        for i in range(n):
            a, b = _tan_in(segs[i]), _tan_out(segs[(i + 1) % n])
            cross = a[0] * b[1] - a[1] * b[0]
            dot = a[0] * b[0] + a[1] * b[1]
            delta = math.atan2(abs(cross), dot)
            if delta < math.radians(min_angle):
                continue
            turn[i] = delta
            cut[i] = max_cut * r
            if delta < math.pi - 1e-3:
                cut[i] = min(cut[i], r * math.tan(delta / 2))

        lengths = [_seg_len(s) for s in segs]
        for _ in range(3):
            for i in range(n):
                total = cut[i - 1] + cut[i]
                if total > 0.9 * lengths[i]:
                    f = 0.9 * lengths[i] / total
                    cut[i - 1] *= f
                    cut[i] *= f

        trimmed = [_trim(segs[i], cut[i - 1], cut[i]) for i in range(n)]
        out = []
        for i in range(n):
            out.append(trimmed[i])
            if cut[i] > 0.01:
                a, b = trimmed[i][-1], trimmed[(i + 1) % n][0]
                corner = segs[i][-1]
                k = 4 / 3 * math.tan(turn[i] / 4) / math.tan(turn[i] / 2) \
                    if turn[i] < math.pi - 1e-3 else 1.0
                out.append((a, _lerp(a, corner, k), _lerp(b, corner, k), b))
        new.append(out)
    return Shape.from_segs(new)


# ---------------------------------------------------------------- primitives


def poly(*pts):
    return Shape.from_segs([[(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]])


def rect(x0, y0, x1, y1):
    return poly((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def oval(cx, cy, rx, ry, k=0.5523):
    """Ellipse-like closed curve. k above 0.5523 makes it squarer."""
    e, n, w, s = (cx + rx, cy), (cx, cy + ry), (cx - rx, cy), (cx, cy - ry)
    return Shape.from_segs([[
        (e, (cx + rx, cy + ry * k), (cx + rx * k, cy + ry), n),
        (n, (cx - rx * k, cy + ry), (cx - rx, cy + ry * k), w),
        (w, (cx - rx, cy - ry * k), (cx - rx * k, cy - ry), s),
        (s, (cx + rx * k, cy - ry), (cx + rx, cy - ry * k), e),
    ]])


def ring(cx, cy, rx, ry, sv, sh, k=0.5523):
    """Oval stroke: sv thick at the sides, sh thick at top and bottom."""
    return oval(cx, cy, rx, ry, k) - oval(cx, cy, rx - sv, ry - sh, k)


def par(xb, xt, y0, y1, t, side=1):
    """Slanted stroke of thickness t with horizontal ends.

    One edge runs from (xb, y0) to (xt, y1); the stroke lies to the right
    of it for side=1 and to the left for side=-1.
    """
    hw = side * t * math.hypot(xt - xb, y1 - y0) / (y1 - y0)
    return poly((xb, y0), (xb + hw, y0), (xt + hw, y1), (xt, y1))


def leg(xb, xt, y0, y1, t):
    """Like par, but (xb, y0) and (xt, y1) are the middle of each end."""
    hw = t * math.hypot(xt - xb, y1 - y0) / (y1 - y0)
    return poly((xb - hw / 2, y0), (xb + hw / 2, y0), (xt + hw / 2, y1), (xt - hw / 2, y1))


def line(p, q, t, ext=0):
    """Straight stroke from p to q with square ends, extended by ext."""
    u = _norm(_sub(q, p))
    n = (-u[1] * t / 2, u[0] * t / 2)
    p, q = _sub(p, _mul(u, ext)), _add(q, _mul(u, ext))
    return poly(_add(p, n), _sub(p, n), _sub(q, n), _add(q, n))


def halfplane(p, q):
    """Everything to the left of the line through p and q, looking from p to q."""
    u = _norm(_sub(q, p))
    n = (-u[1] * BIG, u[0] * BIG)
    a, b = _sub(p, _mul(u, BIG)), _add(q, _mul(u, BIG))
    return poly(a, b, _add(b, n), _add(a, n))


# ------------------------------------------------------------------ SVG input


def svg_path_shapes(svg_text, transform):
    """Every <path> of an SVG as a Shape. Absolute M L H V C Z commands only."""
    shapes = []
    for d in re.findall(r'\sd="([^"]+)"', svg_text):
        tokens = re.findall(r"[MLHVCZ]|-?\d*\.?\d+(?:e-?\d+)?", d)
        contours, segs = [], []
        cur = start = (0.0, 0.0)
        i = 0
        cmd = None

        def num():
            nonlocal i
            i += 1
            return float(tokens[i - 1])

        while i < len(tokens):
            if tokens[i].isalpha():
                cmd = tokens[i]
                i += 1
            if cmd == "Z":
                if segs:
                    if _dist(cur, start) > 1e-9:
                        segs.append((cur, start))
                    contours.append(segs)
                segs, cur = [], start
                continue
            if cmd == "M":
                start = cur = (num(), num())
                cmd = "L"
                continue
            if cmd == "L":
                p = (num(), num())
            elif cmd == "H":
                p = (num(), cur[1])
            elif cmd == "V":
                p = (cur[0], num())
            elif cmd == "C":
                c1, c2, p = (num(), num()), (num(), num()), (num(), num())
                segs.append((cur, c1, c2, p))
                cur = p
                continue
            else:
                raise ValueError(f"unsupported path command {cmd}")
            segs.append((cur, p))
            cur = p
        if segs:
            contours.append(segs)
        mapped = [[tuple(transform(p) for p in seg) for seg in c] for c in contours]
        shapes.append(Shape.from_segs(mapped).clean())
    return shapes
