"""The glyphs of the Zendeus font, drawn in code.

Every measurement comes from the wordmark in reference/wordmark.svg, where
the capitals are 8.4 units tall. One wordmark unit is 1000/12 font units,
which puts the cap height at 700.
"""

import math
from dataclasses import dataclass
from pathlib import Path as FilePath

from geom import (BIG, Shape, _add, _point, halfplane, leg, line, oval, par,
                  poly, rect, ring, round_corners, svg_path_shapes)

UNIT = 1000 / 12    # font units per wordmark unit

CAP = 700           # cap height
HS = 87             # thickness of horizontal bars
VS = 100            # thickness of vertical stems
DS = 97             # thickness of diagonals
RAD = 17            # corner radius
OV = 8              # how far round shapes overshoot the baseline and cap height
MB, MT = 314, 401   # bottom and top of the middle bar
K = 0.6             # squareness of the bowls (0.5523 would be an ellipse)

SB = 80             # side bearing next to a stem
EB = 78             # next to the open end of a bar
RB = 66             # next to a round side
XB = 40             # next to a diagonal

JOIN_OVERLAP = 18   # how far a connecting bar reaches into the next glyph (just past its rounded corners)
TOP_JOIN_EXTRA = 50 # extra space the wordmark leaves at its N-D join
JOIN_BEARING = 80   # left side bearing of the glyphs that can be joined onto

WORDMARK = FilePath(__file__).resolve().parent.parent / "reference" / "wordmark.svg"


@dataclass
class Glyph:
    shape: Shape
    advance: float
    rsb: float = 0


def stem(x=0, y0=0, y1=CAP):
    return rect(x, y0, x + VS, y1)


def bowl(x0, x1, yb, yt, rx):
    """A top bar, a round right side and a bottom bar, open to the left."""
    cy, ry, xc = (yb + yt) / 2, (yt - yb) / 2, x1 - rx
    right = rect(xc - 1, yb - 1, x1 + 1, yt + 1)
    outer = rect(x0, yb, xc, yt) | (oval(xc, cy, rx, ry, K) & right)
    inner = rect(x0 - 50, yb + HS, xc, yt - HS) | (oval(xc, cy, rx - VS, ry - HS, K) & right)
    return outer - inner


def cup(width, yc, k=0.63):
    """Two stems joined by a round bottom, as in U."""
    cx = width / 2
    outer = rect(0, yc, width, CAP) | oval(cx, yc, cx, yc + OV, k)
    inner = rect(VS, yc, width - VS, CAP + 10) | oval(cx, yc, cx - VS, yc - 81, k)
    return outer - inner


def z_shape(width=572, inset=68, t=91):
    """Z: the edges of the diagonal pass `inset` above the bottom-left and
    below the top-right corner. Both of those points lie inside a bar, so
    each bar is cut off along the diagonal; otherwise the end of the bar
    would stick out past it as a small ledge."""
    lo, hi = 0.3, 6.0
    for _ in range(60):
        s = (lo + hi) / 2
        if s * width - (CAP - 2 * inset) - t * math.hypot(1, s) < 0:
            lo = s
        else:
            hi = s
    c = (width / 2, CAP / 2)
    diagonal = line((c[0] - 100, c[1] - 100 * s), (c[0] + 100, c[1] + 100 * s), t, ext=BIG / 4) \
        & rect(0, 0, width, CAP)
    above_lower_edge = halfplane((width, CAP - inset), (width + 1, CAP - inset + s))
    below_upper_edge = halfplane((1, inset + s), (0, inset))
    top = rect(7, CAP - HS, width, CAP) & above_lower_edge
    bottom = rect(0, 0, width + 14, HS) & below_upper_edge
    return top | bottom | diagonal


def wordmark_s():
    """The S is taken straight from the wordmark outline."""
    text = WORDMARK.read_text()
    shapes = svg_path_shapes(text, lambda p: ((p[0] - 53.148) * UNIT, (8.496 - p[1]) * UNIT))
    return shapes[6]


# ------------------------------------------------------------------- letters


def letter_shapes(closed=False):
    """Raw outlines of A-Z. With closed=True the letters that the wordmark
    draws without a full stem (B D E F P R) get a conventional one."""
    stem_top = CAP if closed else MT
    s = {}

    s["A"] = leg(0, 300, 0, CAP, DS) | leg(600, 300, 0, CAP, DS) | rect(75, 165, 525, 165 + HS)
    s["B"] = bowl(0, 560, MB, CAP, 205) | bowl(0, 600, 0, MT, 215) | stem(0, 0, stem_top)

    o = ring(372, CAP / 2, 372, CAP / 2 + OV, VS, HS + 1, K)
    s["C"] = o - rect(432, 222, BIG, 478)
    s["D"] = bowl(0, 673, 0, CAP, 378) | stem(0, 0, stem_top)

    e = rect(0, CAP - HS, 494, CAP) | rect(0, MB, 494, MT) | rect(0, 0, 508, HS)
    s["E"] = e | stem() if closed else e
    s["F"] = rect(0, CAP - HS, 494, CAP) | rect(0, MB, 470, MT) | stem(0, 0, stem_top)
    s["G"] = (o - rect(432, MT, BIG, 478)) | rect(385, MB, 715, MT)
    s["H"] = stem() | stem(520) | rect(0, MB, 620, MT)
    s["I"] = stem()
    s["J"] = cup(470, 250) - rect(-10, 250, 235, CAP + 20)

    arm_hw = DS * math.hypot(380, 450) / 450
    arm = par(100, 480, 250, CAP, DS, -1) & rect(0, 0, BIG, CAP)
    k_leg = leg(465, 150, 0, 560, DS) & halfplane((480 - arm_hw, CAP), (100 - arm_hw, 250))
    s["K"] = stem() | arm | k_leg

    s["L"] = stem() | rect(0, 0, 508, HS)
    # In M and N each stem is cut off along the outer edge of the diagonal
    # it meets, so no corner of the stem sticks out past the diagonal.
    s["M"] = ((stem() & halfplane((424, 0), (82, CAP)))
              | (stem(640) & halfplane((658, CAP), (316, 0)))
              | ((par(424, 82, 0, CAP, DS, -1) | par(316, 658, 0, CAP, DS, 1))
                 & rect(0, 0, 740, CAP)))
    n_hw = (DS + 0.5) * math.hypot(563.6, CAP) / CAP
    s["N"] = ((stem() & halfplane((645.6, 0), (82, CAP)))
              | (stem(502) & halfplane((82 - n_hw, CAP), (645.6 - n_hw, 0)))
              | (par(645.6, 82, 0, CAP, DS + 0.5, -1) & rect(0, 0, 602, CAP)))
    s["O"] = o
    s["P"] = bowl(0, 580, MB, CAP, 205) | stem(0, 0, stem_top)
    counter = oval(372, CAP / 2, 372 - VS, CAP / 2 + OV - HS - 1, K)
    s["Q"] = o | (line((440, 190), (700, -45), DS) - counter)
    s["R"] = s["P"] | leg(530, 300, 0, MB + 40, DS)
    s["S"] = wordmark_s()
    s["T"] = rect(0, CAP - HS, 580, CAP) | stem(240)
    s["U"] = cup(592, 302)
    s["V"] = leg(300, 0, 0, CAP, DS) | leg(300, 600, 0, CAP, DS)
    s["W"] = (leg(200, 0, 0, CAP, DS) | leg(200, 400, 0, CAP, DS)
              | leg(600, 400, 0, CAP, DS) | leg(600, 800, 0, CAP, DS))
    s["X"] = leg(0, 520, 0, CAP, DS) | leg(520, 0, 0, CAP, DS)
    s["Y"] = ((par(250, 0, 300, CAP, DS, 1) & rect(-BIG, 300, 350, CAP))
              | (par(350, 600, 300, CAP, DS, -1) & rect(250, 300, BIG, CAP))
              | stem(250, 0, 305))
    s["Z"] = z_shape()
    return s


# (left, right) side bearings
LETTER_BEARINGS = {
    "A": (XB, XB), "B": (SB, RB), "C": (RB, 50), "D": (SB, 75), "E": (EB, EB),
    "F": (SB, 50), "G": (RB, 70), "H": (SB, SB), "I": (SB, SB), "J": (50, SB),
    "K": (SB, XB), "L": (SB, 50), "M": (SB, SB), "N": (SB, SB), "O": (RB, RB),
    "P": (SB, 56), "Q": (RB, RB), "R": (SB, 50), "S": (RB, RB), "T": (48, 48),
    "U": (SB, SB), "V": (XB, XB), "W": (XB, XB), "X": (XB, XB), "Y": (XB, XB),
    "Z": (70, 55),
}

# Letters the wordmark draws without a full stem; ss01 swaps in closed ones.
OPEN_LETTERS = ["B", "D", "E", "F", "P", "R"]

# Connections, as in the wordmark: Z runs into E along the baseline, and the
# top of N's right stem runs into the top bar of D.
BASELINE_OUT = ["E", "L", "Z"]   # end in a bar on the baseline
BASELINE_IN = ["E", "Z"]         # start with a bar on the baseline
# Two pairs go against those rules: E joins a following Z along the top,
# and M joins a following E along the baseline.
E_TOP_BAR = 494                  # length of E's top bar
Z_TOP_BAR_START = 7              # where Z's top bar starts, from its left edge
TOP_OUT = ["H", "M", "N", "U"]   # end in a stem that reaches the cap height
TOP_IN = ["B", "D", "E", "F", "P", "R"]  # start with a bar at the cap height


# -------------------------------------------------------------------- digits


def two_shape():
    """A round top that runs straight into a diagonal, on a flat foot."""
    cx, rx, ry = 280, 280, 205
    cy = CAP + OV - ry
    a, b = rx - VS / 2, ry - HS / 2     # the middle of the stroke
    foot = (62, HS / 2)

    # Find where a straight line from the foot touches the curve.
    def side(th):
        p = (cx + a * math.cos(th), cy + b * math.sin(th))
        t = (-a * math.sin(th), b * math.cos(th))
        return (p[0] - foot[0]) * t[1] - (p[1] - foot[1]) * t[0]

    lo, hi = -math.pi / 2 + 0.01, -0.01
    for _ in range(60):
        mid = (lo + hi) / 2
        if side(mid) < 0:
            lo = mid
        else:
            hi = mid
    touch = (cx + a * math.cos(lo), cy + b * math.sin(lo))
    n = math.hypot(touch[0] - foot[0], touch[1] - foot[1])
    u = ((touch[0] - foot[0]) / n, (touch[1] - foot[1]) / n)

    past_touch = halfplane(touch, (touch[0] + u[1], touch[1] - u[0]))
    keep = rect(-BIG, cy, BIG, BIG) | (rect(cx, -BIG, BIG, cy + 1) & past_touch)
    top = ring(cx, cy, rx, ry, VS, HS + 1) & keep
    t = 95
    diagonal = line((foot[0] - 200 * u[0], foot[1] - 200 * u[1]), touch, t)
    # The upper edge of the diagonal crosses the left end of the foot, so
    # the foot is cut off along it, as in Z.
    edge = (foot[0] - u[1] * t / 2, foot[1] + u[0] * t / 2)
    below_upper_edge = halfplane((edge[0] + u[0], edge[1] + u[1]), edge)
    bar = rect(0, 0, 575, HS) & below_upper_edge
    return (top | diagonal | bar) & rect(0, 0, BIG, CAP + 20)


def six_shape(width=580, top=260):
    """A round bowl on the baseline with a straight tail. The left edge of
    the tail runs from (top, CAP) down to where it touches the bowl, so
    the two meet without a corner."""
    cx = width / 2
    ry = (MT + OV) / 2
    cy = MT - ry
    # The upper-left quarter of the bowl's outline, from its top to its side.
    quarter = ((cx, cy + ry), (cx - cx * K, cy + ry), (0, cy + ry * K), (0, cy))
    end = (top, CAP)

    def side(t):
        a, b = _point(quarter, t), _point(quarter, t + 1e-4)
        return (a[0] - end[0]) * (b[1] - a[1]) - (a[1] - end[1]) * (b[0] - a[0])

    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if side(mid) * side(0.0) > 0:
            lo = mid
        else:
            hi = mid
    touch = _point(quarter, lo)
    n = math.hypot(end[0] - touch[0], end[1] - touch[1])
    u = ((end[0] - touch[0]) / n, (end[1] - touch[1]) / n)
    across = (u[1] * DS, -u[0] * DS)
    far = (end[0] + 300 * u[0], end[1] + 300 * u[1])
    tail = poly(touch, _add(touch, across), _add(far, across), far) & rect(-BIG, 0, BIG, CAP)
    tail -= oval(cx, cy, cx - VS, ry - HS - 1, K)
    return ring(cx, cy, cx, ry, VS, HS + 1, K) | tail


def seven_shape(width=560, foot=270, inset=68):
    """The right edge of the diagonal passes `inset` below the top-right
    corner, and the bar is cut off along it, as in Z."""
    top = foot + (width - foot) * CAP / (CAP - inset)
    diagonal = par(foot, top, 0, CAP, DS, -1) & rect(0, 0, width, CAP)
    left_of_edge = halfplane((foot, 0), (top, CAP))
    return (rect(0, CAP - HS, width, CAP) & left_of_edge) | diagonal


def digit_shapes():
    s = {}
    low = bowl(0, 590, 0, MT, 215)
    high = bowl(0, 560, MB, CAP, 205)
    s["zero"] = ring(300, CAP / 2, 300, CAP / 2 + OV, VS, HS + 1, K)
    s["one"] = stem(150) | (line((40, 545), (210, 715), 92) & rect(0, 0, 250, CAP))
    s["two"] = two_shape()
    s["three"] = (high | low) - rect(-10, HS + 1, 170, CAP - HS - 1)
    s["four"] = stem(370) | rect(0, 150, 560, 150 + HS) | (par(0, 370, 150 + HS, CAP, DS, 1)
                                                         & rect(0, 0, 470, CAP))
    s["five"] = rect(0, CAP - HS, 540, CAP) | stem(0, MB, CAP) | low
    s["six"] = six_shape()
    s["seven"] = seven_shape()
    s["eight"] = (ring(285, 511, 262, 197, VS, HS + 1, K)
                  | ring(285, 196.5, 285, 204.5, VS, HS + 1, K))
    s["nine"] = s["six"].rot180(290, CAP / 2).clean()
    return s


DIGIT_BEARINGS = {
    "zero": (RB, RB), "one": (60, SB), "two": (60, 60), "three": (60, RB),
    "four": (XB, 50), "five": (SB, RB), "six": (RB, RB), "seven": (55, XB),
    "eight": (RB, RB), "nine": (RB, RB),
}


# --------------------------------------------------------------- punctuation

DOT = 112


def dot(x=0, y=0):
    return rect(x, y, x + DOT, y + DOT)


def comma_shape():
    return dot() | poly((48, 10), (DOT, 10), (DOT, 0), (58, -125), (5, -125))


def punctuation_shapes():
    s = {}
    comma = comma_shape()
    s["period"] = dot()
    s["comma"] = comma
    s["colon"] = dot() | dot(0, 400)
    s["semicolon"] = comma | dot(0, 400)
    s["exclam"] = rect(6, 235, 106, CAP) | dot()
    s["question"] = ((bowl(0, 500, MB, CAP, 200) - rect(-10, MB - 1, 200, MT + 1))
                     | rect(200, 215, 300, MT) | dot(194, 0))
    s["hyphen"] = rect(0, MB, 300, MT)
    s["endash"] = rect(0, MB, 480, MT)
    s["emdash"] = rect(0, MB, 760, MT)
    s["underscore"] = rect(0, -150, 560, -150 + HS)
    s["quotesingle"] = rect(0, 470, VS, CAP)
    s["quotedbl"] = rect(0, 470, VS, CAP) | rect(190, 470, 190 + VS, CAP)
    s["quoteright"] = comma.shift(0, CAP - DOT)
    s["quoteleft"] = comma.rot180(DOT / 2, DOT / 2).shift(0, CAP - DOT - 125)
    s["quotedblright"] = s["quoteright"] | s["quoteright"].shift(190)
    s["quotedblleft"] = s["quoteleft"] | s["quoteleft"].shift(190)
    paren = ring(300, 350, 300, 560, DS, DS) & rect(-10, -100, 300, 800)
    s["parenleft"] = paren
    s["parenright"] = paren.flip_x(150)
    s["slash"] = par(0, 330, -60, CAP + 60, DS, 1)
    s["plus"] = rect(0, MB, 420, MT) | rect(160, 147, 260, 567)
    s["equal"] = rect(0, 205, 420, 205 + HS) | rect(0, 423, 420, 423 + HS)
    return s


PUNCTUATION_BEARINGS = {
    "period": (60, 60), "comma": (55, 60), "colon": (60, 60), "semicolon": (55, 60),
    "exclam": (70, 70), "question": (60, RB), "hyphen": (60, 60), "endash": (50, 50),
    "emdash": (40, 40), "underscore": (0, 0), "quotesingle": (60, 60),
    "quotedbl": (60, 60), "quoteright": (55, 60), "quoteleft": (60, 55),
    "quotedblright": (55, 60), "quotedblleft": (60, 55), "parenleft": (70, 40),
    "parenright": (40, 70), "slash": (30, 30), "plus": (60, 60), "equal": (60, 60),
}


# ------------------------------------------------------------------- accents


def accent_shapes():
    return {
        "acute": par(0, 105, 775, 905, 82, 1),
        "grave": par(105, 0, 775, 905, 82, -1).shift(110),
        "circumflex": leg(40, 150, 775, 905, 70) | leg(260, 150, 775, 905, 70),
        "dieresis": rect(0, 790, 100, 890) | rect(170, 790, 270, 890),
    }


ACCENTED = {base: ["grave", "acute", "circumflex", "dieresis"] for base in "AEIOU"}

CODEPOINTS = {
    "space": " ", "period": ".", "comma": ",", "colon": ":", "semicolon": ";",
    "exclam": "!", "question": "?", "hyphen": "-", "endash": "\u2013",
    "emdash": "\u2014", "underscore": "_", "quotesingle": "'", "quotedbl": '"',
    "quoteright": "\u2019", "quoteleft": "\u2018", "quotedblright": "\u201d",
    "quotedblleft": "\u201c", "parenleft": "(", "parenright": ")", "slash": "/",
    "plus": "+", "equal": "=",
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "Agrave": "\u00c0", "Aacute": "\u00c1", "Acircumflex": "\u00c2", "Adieresis": "\u00c4",
    "Egrave": "\u00c8", "Eacute": "\u00c9", "Ecircumflex": "\u00ca", "Edieresis": "\u00cb",
    "Igrave": "\u00cc", "Iacute": "\u00cd", "Icircumflex": "\u00ce", "Idieresis": "\u00cf",
    "Ograve": "\u00d2", "Oacute": "\u00d3", "Ocircumflex": "\u00d4", "Odieresis": "\u00d6",
    "Ugrave": "\u00d9", "Uacute": "\u00da", "Ucircumflex": "\u00db", "Udieresis": "\u00dc",
}


def place(shape, lsb, rsb, rounded=True):
    """Round the corners, then set the outline between its side bearings."""
    if rounded:
        shape = round_corners(shape, RAD)
    xmin, _, xmax, _ = shape.bounds
    return Glyph(shape.shift(lsb - xmin).clean(), xmax - xmin + lsb + rsb, rsb)


def joined_baseline(g):
    """Extend the baseline bar across the gap to the next glyph."""
    right = g.advance - g.rsb
    bar = rect(right - JOIN_OVERLAP, 0, g.advance + EB + JOIN_OVERLAP, HS)
    return Glyph(g.shape | bar, g.advance, g.rsb)


def joined_top(g):
    """Run a bar from the top of the right stem to the next glyph."""
    right = g.advance - g.rsb
    advance = g.advance + TOP_JOIN_EXTRA
    bar = rect(right - JOIN_OVERLAP, CAP - HS, advance + JOIN_BEARING + JOIN_OVERLAP, CAP)
    return Glyph(g.shape | bar, advance, g.rsb + TOP_JOIN_EXTRA)


def e_joined_to_z(g, z_lsb):
    """Extend E's top bar to the top bar of a following Z."""
    bar = rect(EB + E_TOP_BAR - JOIN_OVERLAP, CAP - HS,
               g.advance + z_lsb + Z_TOP_BAR_START + JOIN_OVERLAP, CAP)
    return Glyph(g.shape | bar, g.advance, g.rsb)


def build_glyphs():
    """Returns (glyphs, cmap): glyph name -> Glyph, and codepoint -> glyph name."""
    glyphs = {
        ".notdef": Glyph((rect(60, 0, 540, CAP) - rect(110, 50, 490, CAP - 50)).clean(), 600),
        "space": Glyph(Shape(), 270),
    }
    cmap = {}

    open_shapes = letter_shapes()
    closed_shapes = letter_shapes(closed=True)
    for name, shape in open_shapes.items():
        l, r = LETTER_BEARINGS[name]
        glyphs[name] = place(shape, l, r, rounded=name != "S")
        cmap[ord(name)] = name
        cmap[ord(name.lower())] = name
    for name in OPEN_LETTERS:
        l, r = LETTER_BEARINGS[name]
        glyphs[name + ".ss01"] = place(closed_shapes[name], l, r)

    for name in BASELINE_OUT:
        glyphs[name + ".bj"] = joined_baseline(glyphs[name])
    glyphs["E.ss01.bj"] = joined_baseline(glyphs["E.ss01"])
    glyphs["M.bj"] = joined_baseline(glyphs["M"])
    z_lsb = LETTER_BEARINGS["Z"][0]
    glyphs["E.tj"] = e_joined_to_z(glyphs["E"], z_lsb)
    glyphs["E.ss01.tj"] = e_joined_to_z(glyphs["E.ss01"], z_lsb)
    for name in TOP_OUT:
        glyphs[name + ".tj"] = joined_top(glyphs[name])

    for shapes, bearings in ((digit_shapes(), DIGIT_BEARINGS),
                             (punctuation_shapes(), PUNCTUATION_BEARINGS)):
        for name, shape in shapes.items():
            glyphs[name] = place(shape, *bearings[name])

    accents = {k: round_corners(v, RAD * 0.7) for k, v in accent_shapes().items()}
    for base, marks in ACCENTED.items():
        for suffix in ("", ".ss01"):
            if base + suffix not in glyphs:
                continue
            g = glyphs[base + suffix]
            xmin, _, xmax, _ = g.shape.bounds
            for mark in marks:
                a = accents[mark]
                axmin, _, axmax, _ = a.bounds
                moved = a.shift((xmin + xmax) / 2 - (axmin + axmax) / 2)
                glyphs[base + mark + suffix] = Glyph(g.shape | moved, g.advance, g.rsb)

    for name, char in CODEPOINTS.items():
        cmap[ord(char)] = name
        if char.lower() != char:
            cmap[ord(char.lower())] = name
    cmap[0x00A0] = "space"
    return glyphs, cmap
