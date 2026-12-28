#!/usr/bin/env python3
"""Generate the window frame of the edition that needs no compiling: SVG files in KDE's Aurorae format.

It follows src/breeze-modificado (12 px corners, title at the left, thin glyphs, a red circle on close under the mouse).
Aurorae cannot cut the window's own corners, so a thin border stays around the content. Writes one folder per variant.

Usage: scripts/gerar-moldura-aurorae.py [out_dir]
"""
import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "src/kwin/aurorae"
P, R, TITLE = 40, 12, 28   # shadow room, corner radius, title bar height
V = {"Dark": dict(bg="#100f0f", bgi="#1c1b1a", edge="#343331", fg="#cecdc3", fgi="#878580", red="#d14d41", on="#100f0f", hover="#343331", a=.55),
     "Light": dict(bg="#fffcf0", bgi="#f2f0e5", edge="#cecdc3", fg="#100f0f", fgi="#6f6e69", red="#af3029", on="#fffcf0", hover="#e6e4d9", a=.30)}
def rgb(h): return ",".join(str(int(h[i:i+2], 16)) for i in (1, 3, 5))
def frame(prefix, bg, c, strength, ox):
    """Nine cells: corners C x C, edges 20 long; the shadow falls off outside the P margin."""
    C, E = P + R, 20
    def stops(r0):  # from the window's edge (r0) outwards
        return "".join(f'<stop offset="{(r0 + P * t) / (r0 + P):.4f}" stop-color="#100f0f" stop-opacity="{c["a"] * strength * (1 - t) ** 2.4:.4f}"/>'
                       for t in (i / 10 for i in range(11)))
    out, g = [], []
    W = 2 * C + E
    ids = {"topleft": (0, 0), "topright": (C + E, 0), "bottomleft": (0, C + E), "bottomright": (C + E, C + E)}
    for n, (x, y) in ids.items():
        cx, cy = (x + C if "left" in n else x), (y + C if "top" in n else y)
        gid = f"{prefix}-{n}-g"
        g.append(f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="{cx}" cy="{cy}" r="{C}">{stops(R)}</radialGradient>')
        sx, sy = (-1 if "left" in n else 1), (-1 if "top" in n else 1)
        sweep = 1 if sx * sy > 0 else 0
        pie = lambda r: f"M{cx} {cy} L{cx + sx * r} {cy} A{r} {r} 0 0 {sweep} {cx} {cy + sy * r} Z"
        out.append(f'<g id="{prefix}-{n}"><rect x="{x}" y="{y}" width="{C}" height="{C}" fill="none"/><path d="{pie(C)}" fill="url(#{gid})"/>'
                   f'<path d="{pie(R)}" fill="{c["edge"]}"/><path d="{pie(R - 1)}" fill="{bg}"/></g>')
    def edge(n, x, y, w, h, x1, y1, x2, y2, body, line):
        gid = f"{prefix}-{n}-g"
        g.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{stops(0)}</linearGradient>')
        out.append(f'<g id="{prefix}-{n}"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{gid})"/>'
                   f'<rect x="{body[0]}" y="{body[1]}" width="{body[2]}" height="{body[3]}" fill="{bg}"/><rect x="{line[0]}" y="{line[1]}" width="{line[2]}" height="{line[3]}" fill="{c["edge"]}"/></g>')
    edge("top", C, 0, E, C, 0, P, 0, 0, (C, P, E, R), (C, P, E, 1))
    edge("bottom", C, C + E, E, C, 0, C + E + R, 0, W, (C, C + E, E, R), (C, C + E + R - 1, E, 1))
    edge("left", 0, C, C, E, P, 0, 0, 0, (P, C, R, E), (P, C, 1, E))
    edge("right", C + E, C, C, E, C + E + R, 0, W, 0, (C + E, C, R, E), (C + E + R - 1, C, 1, E))
    out.append(f'<rect id="{prefix}-center" x="{C}" y="{C}" width="{E}" height="{E}" fill="{bg}"/>')
    return f'<g transform="translate({ox} 0)">{"".join(out)}</g>', "".join(g), W
GLYPH = {"close": "M7 7 L15 15 M15 7 L7 15", "minimize": "M6.5 11 H15.5", "maximize": "M8.5 6.5 H13.5 A2 2 0 0 1 15.5 8.5 V13.5 A2 2 0 0 1 13.5 15.5 H8.5 A2 2 0 0 1 6.5 13.5 V8.5 A2 2 0 0 1 8.5 6.5 Z",
         "restore": "M9 8 V7 A1.5 1.5 0 0 1 10.5 5.5 H15 A1.5 1.5 0 0 1 16.5 7 V11.5 A1.5 1.5 0 0 1 15 13 H14 M7 8.5 H12 A1.5 1.5 0 0 1 13.5 10 V15 A1.5 1.5 0 0 1 12 16.5 H7 A1.5 1.5 0 0 1 5.5 15 V10 A1.5 1.5 0 0 1 7 8.5 Z",
         "keepabove": "M6.5 12.5 L11 8 L15.5 12.5", "keepbelow": "M6.5 9.5 L11 14 L15.5 9.5", "alldesktops": "M11 8 A3 3 0 1 1 10.99 8 Z"}
def button(kind, c):
    parts = []
    for i, (state, ink, disc) in enumerate((("active", c["fg"], None), ("inactive", c["fgi"], None), ("hover", None, 1), ("hover-inactive", None, 1), ("pressed", None, .8), ("pressed-inactive", None, .8), ("deactivated", c["fgi"], None))):
        fill = c["red"] if kind == "close" else c["hover"]
        ink = ink or (c["on"] if kind == "close" else c["fg"])
        bg = f'<circle cx="11" cy="11" r="10" fill="{fill}" fill-opacity="{disc}"/>' if disc else ""
        parts.append(f'<g id="{state}-center" transform="translate({i * 30} 0)"><rect width="22" height="22" fill="#100f0f" fill-opacity="0.004"/>{bg}<path d="{GLYPH[kind]}" fill="none" stroke="{ink}" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/></g>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="210" height="22" viewBox="0 0 210 22">{"".join(parts)}</svg>'
for v, c in V.items():
    name = f"FlexokiRams{v}"; d = OUT / name; d.mkdir(parents=True, exist_ok=True)
    a, ga, W = frame("decoration", c["bg"], c, 1, 0); b, gb, _ = frame("decoration-inactive", c["bgi"], c, .6, 200)
    full = "".join(f'<rect id="{p}-center" x="{400 + 30 * i}" y="0" width="20" height="20" fill="{col}"/>' for i, (p, col) in enumerate((("decoration-maximized", c["bg"]), ("decoration-maximized-inactive", c["bgi"]))))
    (d / "decoration.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="460" height="{W}" viewBox="0 0 460 {W}"><defs>{ga}{gb}</defs>{a}{b}{full}</svg>')
    for k in GLYPH: (d / f"{k}.svg").write_text(button(k, c))
    (d / f"{name}rc").write_text(f"""[General]
ActiveTextColor={rgb(c['fg'])}
InactiveTextColor={rgb(c['fgi'])}
Animation=0
UseTextShadow=false
TitleAlignment=Left
TitleVerticalAlignment=Center
Shadow=true

[Layout]
BorderLeft=1
BorderRight=1
BorderBottom=1
TitleEdgeTop=3
TitleEdgeBottom=3
TitleEdgeLeft=6
TitleEdgeRight=4
TitleEdgeTopMaximized=3
TitleEdgeBottomMaximized=3
TitleEdgeLeftMaximized=6
TitleEdgeRightMaximized=4
TitleBorderLeft=8
TitleBorderRight=8
TitleHeight={TITLE - 6}
ButtonWidth=22
ButtonHeight=22
ButtonSpacing=2
ButtonMarginTop=0
ExplicitButtonSpacer=8
PaddingTop={P}
PaddingBottom={P}
PaddingLeft={P}
PaddingRight={P}
""")
    info = {"KPackageStructure": "aurorae", "KPlugin": {"Authors": [{"Name": "Paulo V."}], "Id": name, "Name": f"Flexoki-Rams {v}", "License": "LGPL-2.1-or-later", "Version": "0.1.0"}}
    (d / "metadata.json").write_text(json.dumps(info, indent=4) + "\n")
    (d / "metadata.desktop").write_text(f"[Desktop Entry]\nName=Flexoki-Rams {v}\nX-KDE-PluginInfo-Name={name}\nX-KDE-PluginInfo-Version=0.1.0\nX-KDE-PluginInfo-License=LGPL-2.1-or-later\n")
