"""Build the Zendeus font: dist/Zendeus-Regular.otf and .woff2, plus a
self-contained preview page in preview/index.html.

Run from the project root:  python src/build.py
"""

import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen

import glyphs as G

ROOT = Path(__file__).resolve().parent.parent
FAMILY = "Zendeus"
STYLE = "Regular"
VERSION = "0.100"
ASCENT, DESCENT = 940, -200

# Pairs that sit too far apart without help: (left glyphs, right glyphs, shift).
KERNING = [
    ("A", "T V W Y", -70), ("T V W Y", "A", -70),
    ("A", "quoteright quotedblright", -60),
    ("L", "T V W Y", -70), ("L", "quoteright quotedblright", -70),
    ("T", "J", -60), ("F P", "A J", -55),
    ("F P T V W Y", "period comma", -80),
    ("V W Y", "J", -40),
    ("K X", "C G O Q", -25),
    ("C D G O Q", "A T V W X Y", -22), ("A T V W X Y", "C G O Q", -22),
    ("R", "T V W Y", -18),
]


def feature_code(names):
    def cls(items, suffix=""):
        return "[" + " ".join(i + suffix for i in items) + "]"

    ss01_from = list(G.OPEN_LETTERS) + ["E.bj", "E.tj"]
    ss01_to = [n + ".ss01" for n in G.OPEN_LETTERS] + ["E.ss01.bj", "E.ss01.tj"]
    for name in names:
        if name.endswith(".ss01") and name[:-5] not in ss01_from:
            ss01_from.append(name[:-5])
            ss01_to.append(name)

    kern = "\n".join(f"  enum pos [{a}] [{b}] {v};" for a, b, v in KERNING)
    return f"""
languagesystem DFLT dflt;
languagesystem latn dflt;

# Connections between letters, as in the wordmark.
feature calt {{
  # Two pairs with their own join; they come first so they win.
  sub E' Z by E.tj;
  sub M' E by M.bj;
  # A bar on the baseline runs on into the next bar (Z into E).
  sub {cls(G.BASELINE_OUT)}' {cls(G.BASELINE_IN)} by {cls(G.BASELINE_OUT, ".bj")};
  # The top of a stem runs on into the next top bar (N into D).
  sub {cls(G.TOP_OUT)}' {cls(G.TOP_IN)} by {cls(G.TOP_OUT, ".tj")};
}} calt;

# Conventional letters with a full stem, in place of the open ones.
feature ss01 {{
  featureNames {{ name "Closed letterforms"; }};
  sub {cls(ss01_from)} by {cls(ss01_to)};
}} ss01;

feature kern {{
{kern}
}} kern;
"""


def charstring(glyph):
    pen = T2CharStringPen(round(glyph.advance), None)
    for segs in glyph.shape.contours():
        pen.moveTo(tuple(round(v) for v in segs[0][0]))
        for seg in segs:
            pts = [tuple(round(v) for v in p) for p in seg[1:]]
            if len(pts) == 1:
                pen.lineTo(pts[0])
            else:
                pen.curveTo(*pts)
        pen.closePath()
    return pen.getCharString()


def build():
    glyphs, cmap = G.build_glyphs()
    order = [".notdef", "space"] + sorted(n for n in glyphs if n not in (".notdef", "space"))

    fb = FontBuilder(unitsPerEm=1000, isTTF=False)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    ps_name = f"{FAMILY}-{STYLE}"
    fb.setupCFF(ps_name, {"FullName": f"{FAMILY} {STYLE}", "FamilyName": FAMILY},
                {n: charstring(glyphs[n]) for n in order}, {})
    metrics = {}
    for n in order:
        b = glyphs[n].shape.bounds
        metrics[n] = (round(glyphs[n].advance), round(b[0]) if b[2] > b[0] else 0)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT)
    fb.setupNameTable({
        "familyName": FAMILY, "styleName": STYLE,
        "uniqueFontIdentifier": f"{VERSION};{ps_name}",
        "fullName": f"{FAMILY} {STYLE}", "psName": ps_name,
        "version": f"Version {VERSION}",
    })
    fb.setupOS2(sTypoAscender=ASCENT, sTypoDescender=DESCENT, sTypoLineGap=0,
                usWinAscent=ASCENT, usWinDescent=-DESCENT, sCapHeight=G.CAP,
                sxHeight=G.CAP, usWeightClass=400, usWidthClass=7,
                achVendID="ZNDS", fsType=0)
    fb.setupPost()
    addOpenTypeFeaturesFromString(fb.font, feature_code(order))

    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    otf = dist / f"{ps_name}.otf"
    fb.save(otf)
    fb.font.flavor = "woff2"
    woff2 = dist / f"{ps_name}.woff2"
    fb.save(woff2)

    template = (ROOT / "src" / "preview.html").read_text()
    logo = (ROOT / "reference" / "wordmark.svg").read_text()
    page = (template
            .replace("{{FONT}}", base64.b64encode(woff2.read_bytes()).decode())
            .replace("{{LOGO}}", logo[logo.index("<svg"):]))
    (ROOT / "preview").mkdir(exist_ok=True)
    (ROOT / "preview" / "index.html").write_text(page)

    print(f"{len(order)} glyphs -> {otf.relative_to(ROOT)} ({otf.stat().st_size} bytes), "
          f"{woff2.relative_to(ROOT)} ({woff2.stat().st_size} bytes)")


if __name__ == "__main__":
    build()
