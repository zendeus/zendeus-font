"""Render text with the built font to a PNG, shaped by HarfBuzz, so the
connections and kerning show up exactly as a browser would draw them.

  python src/render.py out.png "ZENDEUS" "HELLO WORLD" --features=-calt
  python src/render.py out.png --overlay      # font over the original wordmark
"""

import json
import subprocess
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "dist" / "Zendeus-Regular.otf"
UNIT = 1000 / 12


def shape(text, features):
    cmd = ["hb-shape", "--output-format=json", str(FONT), text]
    if features:
        cmd.insert(1, f"--features={features}")
    return json.loads(subprocess.run(cmd, check=True, capture_output=True, text=True).stdout)


def line_paths(glyph_set, text, features):
    x, parts = 0, []
    for g in shape(text, features):
        pen = SVGPathPen(glyph_set)
        glyph_set[g["g"]].draw(pen)
        parts.append((x + g["dx"], pen.getCommands()))
        x += g["ax"]
    return x, parts


def main():
    args = sys.argv[1:]
    out = Path(args.pop(0))
    features = next((a.split("=", 1)[1] for a in args if a.startswith("--features=")), "")
    overlay = "--overlay" in args
    lines = [a for a in args if not a.startswith("--")] or ["ZENDEUS"]
    glyph_set = TTFont(FONT).getGlyphSet()

    body, width, y = [], 0, 0
    line_height = 1000
    for text in lines:
        y += line_height
        w, parts = line_paths(glyph_set, text, features)
        width = max(width, w)
        fill = 'fill="#06c" fill-opacity="0.6"' if overlay else 'fill="#111"'
        for x, d in parts:
            body.append(f'<path transform="translate({x} {y}) scale(1 -1)" d="{d}" {fill}/>')
    if overlay:
        # The wordmark's Z starts at x=0; the font's Z has a 70 unit side bearing.
        svg = (ROOT / "reference" / "wordmark.svg").read_text().replace('fill="white"', 'fill="#e22" fill-opacity="0.6"')
        inner = svg[svg.index(">", svg.index("<svg")) + 1:svg.rindex("</svg>")]
        body.insert(0, f'<g transform="translate(70 {line_height - 8.496 * UNIT}) scale({UNIT})">{inner}</g>')
    height = y + 300
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-60 0 {width + 120} {height}">'
           f'<rect x="-60" width="{width + 120}" height="{height}" fill="white"/>{"".join(body)}</svg>')
    tmp = out.with_suffix(".svg")
    tmp.write_text(svg)
    px = next((a.split("=", 1)[1] for a in args if a.startswith("--width=")), "1800")
    subprocess.run(["rsvg-convert", "-w", px, "-o", str(out), str(tmp)], check=True)


if __name__ == "__main__":
    main()
