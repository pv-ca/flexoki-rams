#!/usr/bin/env python3
"""Generate the Plasma Style frame SVGs (popups, panel, tooltips) with 12 px corners.

Breeze draws these frames with 6 px corners. This script rebuilds each frame from
scratch with radius R, reading from the matching Breeze file only what must stay
Breeze's: the hint sizes (content and shadow margins), the fill opacity and whether
the 1 px edge line exists. The element IDs stay the ones Plasma's FrameSvg reads.

Usage: scripts/gerar-molduras.py [breeze_dir] [out_dir]
"""
import gzip
import re
import sys
from pathlib import Path

R = 12          # corner radius (DESIGN.md, Q11: panel and popups 12 px)
S = 10          # shadow size, as in Breeze
FILES = ["dialogs/background", "widgets/panel-background", "widgets/tooltip"]
VARIANTS = ["", "translucent/", "solid/"]
# Concentric corners: 12 px outer minus 6 px padding = 6 px inner, the button radius (Q11).
MARGIN = {"dialogs/background": 6, "widgets/tooltip": 6}
EDGE = 0.22     # opacity of the text-color line around popups and tooltips, the dock plate's (ShellMaterial.qml)

BREEZE = Path(sys.argv[1] if len(sys.argv) > 1 else "/usr/share/plasma/desktoptheme/default")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent
           / "src/plasma/desktoptheme/flexoki-rams")

SIDES = ["top", "bottom", "left", "right"]


def rect_size(src, eid):
    m = re.search(r'<rect\b[^>]*\bid="%s"[^>]*>' % re.escape(eid), src, re.S)
    if not m:
        return None
    tag = m.group(0)
    w = float(re.search(r'\bwidth="([^"]+)"', tag).group(1))
    h = float(re.search(r'\bheight="([^"]+)"', tag).group(1))
    if re.search(r'transform="rotate\((-?90|270)\)"', tag):
        w, h = h, w  # Breeze rotates some hints; Plasma reads the rendered size
    return w, h


def edge_lines(src):
    """Opacity of the 1 px outer line on each side of the Breeze frame, or None."""
    lines = {}
    for side in SIDES:
        g = re.search(r'<g\b[^>]*\bid="%s"[^>]*>(.*?)</g>' % side, src, re.S)
        p = g and re.search(r'<path\b[^>]*?opacity[:=]"?([0-9.]+)', g.group(1), re.S)
        lines[side] = p.group(1) if p else None
    return lines


def corner(name, r):
    """Quarter disc of radius r around the tile's arc center, with the tile's full R x R bounds.

    The degenerate points on the tile edges keep the element R x R, so FrameSvg sizes the
    border by R even when r < R (the mask is inset 1 px, as in Breeze)."""
    left, top = "left" in name, name.startswith("top")
    cx, cy = (R if left else 0), (R if top else 0)
    sx, sy = (-1 if left else 1), (-1 if top else 1)
    k = 0.5523 * r  # cubic Bezier handle for a quarter circle
    return (f"M {cx},{cy} H {cx + sx * R} H {num(cx + sx * r)} "
            f"C {num(cx + sx * r)},{num(cy + sy * k)} {num(cx + sx * k)},{num(cy + sy * r)} {cx},{num(cy + sy * r)} "
            f"V {cy + sy * R} Z")


def corner_line(name):
    """The 1 px line along a corner's arc, joining the lines of its two edges. A filled ring: a stroke would make the tile
    larger than R x R for Plasma, and its inner sides would show as an L."""
    left, top = "left" in name, name.startswith("top")
    cx, cy, q = (R if left else 0), (R if top else 0), R - 1
    sx, sy, turn = (-1 if left else 1), (-1 if top else 1), int(left == top)
    return (f'<path d="M {cx + sx * R},{cy} A {R},{R} 0 0 {turn} {cx},{cy + sy * R} V {cy + sy * q} '
            f'A {q},{q} 0 0 {1 - turn} {cx + sx * q},{cy} Z" class="ColorScheme-Text" fill="currentColor" opacity="{EDGE}"/>')


def num(v):
    return f"{v:g}"


def hint(eid, w, h, x, y, color):
    return f'<rect id="{eid}" x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" fill="{color}"/>'


def frame(prefix, ox, oy, fill, lines, inset=0, outlined=False):
    """Frame tiles at (ox, oy): corners R x R, edges R thick, center 32 x 32. Outlined: a 1 px text-color line around."""
    C = 32
    p = prefix
    out = []
    corners = {"topleft": (0, 0), "topright": (R + C, 0), "bottomleft": (0, R + C), "bottomright": (R + C, R + C)}
    for name, (x, y) in corners.items():
        out.append(f'<g id="{p}{name}" transform="translate({num(ox+x)},{num(oy+y)})">'
                   f'<path d="{corner(name, R - inset)}" {fill}/>{corner_line(name) if outlined else ""}</g>')
    edges = {
        "top": (R, 0, C, R, f"M 0,0 H {C} V 1 H 0 Z"),
        "bottom": (R, R + C, C, R, f"M 0,{R-1} H {C} V {R} H 0 Z"),
        "left": (0, R, R, C, f"M 0,0 H 1 V {C} H 0 Z"),
        "right": (R + C, R, R, C, f"M {R-1},0 H {R} V {C} H {R-1} Z"),
    }
    for name, (x, y, w, h, d) in edges.items():
        op = lines.get(name)
        edge_line = (f'<path d="{d}" class="ColorScheme-Text" fill="currentColor" opacity="{EDGE}"/>' if outlined else
                     f'<path d="{d}" class="ColorScheme-Background" fill="currentColor" opacity="{op}"/>' if op else "")
        out.append(f'<g id="{p}{name}" transform="translate({num(ox+x)},{num(oy+y)})">'
                   f'<rect width="{w}" height="{h}" {fill}/>{edge_line}</g>')
    out.append(f'<g id="{p}center" transform="translate({num(ox+R)},{num(oy+R)})">'
               f'<rect width="{C}" height="{C}" {fill}/></g>')
    return out


def shadow(ox, oy):
    """Shadow tiles: S px of gradient outside the window plus R px under it."""
    T = S + R
    C = 32
    clear = 'fill="#000" fill-opacity="0.004"'  # keeps the tile size, draws nothing
    out = []
    # Corner tiles drawn as top-left, the others mirrored. Gradient centered on the arc center.
    mirror = {"topleft": (1, 1, 0, 0), "topright": (-1, 1, T + C + T, 0),
              "bottomleft": (1, -1, 0, T + C + T), "bottomright": (-1, -1, T + C + T, T + C + T)}
    k = 0.5523 * R
    shade = f"M 0,0 H {T} V {S} C {num(T-k)},{S} {S},{num(T-k)} {S},{T} H 0 Z"
    under = f"M {S},{T} C {S},{num(T-k)} {num(T-k)},{S} {T},{S} V {T} Z"
    for name, (sx, sy, tx, ty) in mirror.items():
        out.append(f'<g id="shadow-{name}" transform="translate({num(ox+tx)},{num(oy+ty)}) scale({sx},{sy})">'
                   f'<path d="{under}" {clear}/>'
                   f'<path d="{shade}" fill="url(#shadow-corner)"/></g>')
    out.append(f'<g id="shadow-top" transform="translate({num(ox+T)},{num(oy)})">'
               f'<rect width="{C}" height="{S}" fill="url(#shadow-top-g)"/>'
               f'<rect y="{S}" width="{C}" height="{R}" {clear}/></g>')
    out.append(f'<g id="shadow-bottom" transform="translate({num(ox+T)},{num(oy+T+C)})">'
               f'<rect width="{C}" height="{R}" {clear}/>'
               f'<rect y="{R}" width="{C}" height="{S}" fill="url(#shadow-bottom-g)"/></g>')
    out.append(f'<g id="shadow-left" transform="translate({num(ox)},{num(oy+T)})">'
               f'<rect width="{S}" height="{C}" fill="url(#shadow-left-g)"/>'
               f'<rect x="{S}" width="{R}" height="{C}" {clear}/></g>')
    out.append(f'<g id="shadow-right" transform="translate({num(ox+T+C)},{num(oy+T)})">'
               f'<rect width="{R}" height="{C}" {clear}/>'
               f'<rect x="{R}" width="{S}" height="{C}" fill="url(#shadow-right-g)"/></g>')
    out.append(f'<g id="shadow-center" transform="translate({num(ox+T)},{num(oy+T)})">'
               f'<rect width="{C}" height="{C}" {clear}/></g>')
    return out


def defs():
    # Breeze's shadow falloff along a side, 0.2 at the window edge to 0 at S px out.
    side = [(0, .2), (1 / 3, .1), (.5, .05), (7 / 12, .025), (1, 0)]
    stops = "".join(f'<stop offset="{num(o)}" stop-color="#000" stop-opacity="{a:g}"/>' for o, a in side)
    # The corner gradient starts at the arc center, so the side falloff starts at R / (R + S).
    corner = '<stop offset="0" stop-color="#000" stop-opacity="0.2"/>' + "".join(
        f'<stop offset="{num((R + o * S) / (R + S))}" stop-color="#000" stop-opacity="{a:g}"/>' for o, a in side)
    T = S + R
    lin = {"top": (0, S, 0, 0), "bottom": (0, R, 0, R + S), "left": (S, 0, 0, 0), "right": (R, 0, R + S, 0)}
    g = [f'<linearGradient id="shadow-{n}-g" gradientUnits="userSpaceOnUse" '
         f'x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{stops}</linearGradient>' for n, (x1, y1, x2, y2) in lin.items()]
    g.append(f'<radialGradient id="shadow-corner" gradientUnits="userSpaceOnUse" cx="{T}" cy="{T}" r="{T}">{corner}</radialGradient>')
    return g


def build(src, rel):
    solid = 'opacity:0.85;fill:currentColor' not in src
    opacity = "" if solid else ' opacity="0.85"'
    fill = f'class="ColorScheme-Background" fill="currentColor"{opacity}'

    C = 32
    W = R + C + R
    body = []
    body += frame("", 0, 0, fill, edge_lines(src), outlined=rel in MARGIN)
    # Masks are not antialiased; Breeze insets their corners 1 px so no pixel shows past the frame.
    body += frame("mask-", W + 8, 0, 'fill="#000"', {}, inset=1)

    if 'id="thick-center"' in src:
        body.append(f'<g id="thick-center" transform="translate({num(2 * (W + 8) + R)},{R})">'
                    f'<rect width="{C}" height="{C}" {fill}/></g>')

    shadow_x = 3 * (W + 8)
    body += shadow(shadow_x, 0)

    hints = []
    y = 2 * (S + R) + C + 8  # below the shadow tiles
    for eid in sorted(set(re.findall(r'\bid="((?:shadow-|thick-)?hint-[a-z-]+)"', src))):
        size = rect_size(src, eid)
        if size is None:
            continue
        w, h = size
        side = next((s for s in SIDES if f"-{s}-" in eid), None)
        if eid.startswith("hint-") and eid.endswith("-margin") and rel in MARGIN:
            m = MARGIN[rel]
            w, h = (w, m) if side in ("top", "bottom") else (m, h)
        color = "#00ff00" if eid.endswith("-inset") else "#ff6600" if "tile" in eid else "#ff00ff"
        hints.append(hint(eid, w, h, len(hints) * 12, y, color))

    out = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!-- Generated by scripts/gerar-molduras.py from Breeze; do not edit by hand. -->\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{shadow_x + 2 * (S + R) + C}" height="{y + 40}">\n'
        '<defs><style type="text/css" id="current-color-scheme">'
        '.ColorScheme-Text { color:#232629; } .ColorScheme-Background { color:#eff0f1; }</style>\n'
        + "\n".join(defs()) + "\n</defs>\n" + "\n".join(body + hints) + "\n</svg>\n"
    )
    return out


def main():
    for v in VARIANTS:
        for rel in FILES:
            src = gzip.decompress((BREEZE / f"{v}{rel}.svgz").read_bytes()).decode()
            dst = OUT / f"{v}{rel}.svgz"
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(gzip.compress(build(src, rel).encode(), mtime=0))
            print(dst.relative_to(OUT))


if __name__ == "__main__":
    main()
