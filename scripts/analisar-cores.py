#!/usr/bin/env python3
"""Measure how the color schemes use color, in perceptual terms instead of by eye.

  scripts/analisar-cores.py [src/color-schemes/*.colors]

Prints, per scheme: the surface ladder (OKLab lightness steps), text contrast (WCAG 2 ratio and APCA Lc), the hue,
lightness and chroma of the accent roles (OKLCH), whether status colors stay apart for the three kinds of color
blindness (Machado 2009, severity 1.0), and how far each color is from the official Flexoki palette.
Thresholds are the published ones where one exists (WCAG 4.5:1 and 3:1; APCA Lc 75 body text, 60 large text) and
rules of thumb where not (OKLab distance x100: under 2 is not noticeable, under 8 is easy to confuse for small marks).
"""
import itertools
import json
import math
import re
import sys
from pathlib import Path

# Official Flexoki: the extended palette (every accent from 50 to 950, and the base scale) read from stephango.com/flexoki,
# plus paper and black, which the page lists apart.
_dados = json.loads((Path(__file__).resolve().parent / "dados" / "flexoki-estendido.json").read_text())["cores"]
OFFICIAL = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in _dados.items()}
OFFICIAL.update({"paper": (255, 252, 240), "black": (16, 15, 15)})
for _name, _hex in (("base-50", "F2F0E5"), ("base-100", "E6E4D9"), ("base-150", "DAD8CE"), ("base-200", "CECDC3"),
                    ("base-300", "B7B5AC"), ("base-400", "9F9D96"), ("base-500", "878580"), ("base-600", "6F6E69"),
                    ("base-700", "575653"), ("base-800", "403E3C"), ("base-850", "343331"), ("base-900", "282726"),
                    ("base-950", "1C1B1A")):  # github.com/kepano/flexoki README
    OFFICIAL[_name] = tuple(int(_hex[i:i + 2], 16) for i in (0, 2, 4))

CVD = {  # Machado, Oliveira, Fernandes 2009, severity 1.0, applied to linear RGB
    "protanopia": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deuteranopia": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "tritanopia": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}


def linear(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def srgb(v):
    v = min(1.0, max(0.0, v))
    return 255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)


def oklab(rgb):
    r, g, b = (linear(c) for c in rgb)
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def oklch(rgb):
    L, a, b = oklab(rgb)
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def delta(a, b):  # OKLab distance x100
    return 100 * math.dist(oklab(a), oklab(b))


def luminance(rgb):
    r, g, b = (linear(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def wcag(fg, bg):
    hi, lo = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def apca(text, bg):  # APCA-W3 0.0.98G-4g
    def y(rgb):
        v = 0.2126729 * (rgb[0] / 255) ** 2.4 + 0.7151522 * (rgb[1] / 255) ** 2.4 + 0.0721750 * (rgb[2] / 255) ** 2.4
        return v + (0.022 - v) ** 1.414 if v < 0.022 else v
    yt, yb = y(text), y(bg)
    if abs(yb - yt) < 0.0005:
        return 0.0
    if yb > yt:
        s = (yb ** 0.56 - yt ** 0.57) * 1.14
        return 0.0 if s < 0.1 else (s - 0.027) * 100
    s = (yb ** 0.65 - yt ** 0.62) * 1.14
    return 0.0 if s > -0.1 else (s + 0.027) * 100


def simulate(rgb, matrix):
    lin = [linear(c) for c in rgb]
    return tuple(srgb(sum(m * c for m, c in zip(row, lin))) for row in matrix)


def hexa(rgb):
    return "#%02X%02X%02X" % tuple(round(c) for c in rgb)


def parse(path):
    groups, current = {}, None
    for line in Path(path).read_text().splitlines():
        m = re.match(r"\[(.+?)\]$", line.strip())
        if m:
            current = groups.setdefault(m.group(1), {})
        elif current is not None and re.match(r"\w+=\d+,\d+,\d+$", line.strip()):
            k, v = line.strip().split("=")
            current[k] = tuple(int(x) for x in v.split(","))
    return groups


def nearest(rgb):
    name = min(OFFICIAL, key=lambda n: delta(rgb, OFFICIAL[n]))
    return name, delta(rgb, OFFICIAL[name])


def report(path):
    g = parse(path)
    print(f"\n{'=' * 100}\n{Path(path).name}\n{'=' * 100}")

    print("\nSurface ladder (OKLab lightness L, 0 black to 1 white; step = L difference to the row above)")
    rows = [("Window", g["Colors:Window"]["BackgroundNormal"]), ("Window alt", g["Colors:Window"]["BackgroundAlternate"]),
            ("View", g["Colors:View"]["BackgroundNormal"]), ("Button", g["Colors:Button"]["BackgroundNormal"]),
            ("Button alt", g["Colors:Button"]["BackgroundAlternate"]), ("Tooltip", g["Colors:Tooltip"]["BackgroundNormal"]),
            ("Selection", g["Colors:Selection"]["BackgroundNormal"])]
    prev = None
    for name, c in sorted(rows, key=lambda r: oklab(r[1])[0]):
        L = oklab(c)[0]
        print(f"  {name:11} {hexa(c)}  L={L:.3f}" + (f"  step +{L - prev:.3f}" if prev is not None else ""))
        prev = L

    print("\nText on its own background (WCAG ratio / APCA Lc; need 4.5 and 75 for body text, 3 and 60 for secondary)")
    for grp in ("Window", "View", "Button", "Tooltip", "Selection"):
        d = g[f"Colors:{grp}"]
        bg = d["BackgroundNormal"]
        cells = []
        for key in ("ForegroundNormal", "ForegroundInactive", "ForegroundLink", "ForegroundVisited", "ForegroundPositive",
                    "ForegroundNeutral", "ForegroundNegative"):
            cells.append(f"{key[10:14]} {wcag(d[key], bg):4.1f}/{abs(apca(d[key], bg)):3.0f}")
        print(f"  {grp:9} " + "  ".join(cells))

    print("\nAccent roles in OKLCH (lightness, chroma, hue in degrees)")
    win = g["Colors:Window"]
    roles = [("Selection bg", g["Colors:Selection"]["BackgroundNormal"]), ("Focus ring", win["DecorationFocus"]),
             ("Link/active", win["ForegroundLink"]), ("Visited", win["ForegroundVisited"]),
             ("Positive", win["ForegroundPositive"]), ("Neutral", win["ForegroundNeutral"]),
             ("Negative", win["ForegroundNegative"])]
    for name, c in roles:
        L, C, h = oklch(c)
        print(f"  {name:13} {hexa(c)}  L={L:.2f} C={C:.3f} h={h:5.0f}")
    hues = sorted({round(oklch(c)[2]) for _, c in roles})
    gaps = [(b - a) for a, b in zip(hues, hues[1:] + [hues[0] + 360])]
    print(f"  hue gaps around the wheel: {gaps} (largest empty arc {max(gaps)} degrees)")

    print("\nStatus and accent colors under color blindness (OKLab distance x100; under 8 = easy to confuse)")
    marks = {"Negative": win["ForegroundNegative"], "Neutral": win["ForegroundNeutral"], "Positive": win["ForegroundPositive"],
             "Selection": g["Colors:Selection"]["BackgroundNormal"], "Link": win["ForegroundLink"],
             "Visited": win["ForegroundVisited"]}
    for (n1, c1), (n2, c2) in itertools.combinations(marks.items(), 2):
        vals = {"normal": delta(c1, c2)}
        for kind, matrix in CVD.items():
            vals[kind] = delta(simulate(c1, matrix), simulate(c2, matrix))
        worst = min(vals, key=vals.get)
        flag = "  <-- confusable" if vals[worst] < 8 else ""
        print(f"  {n1:9} vs {n2:9} " + " ".join(f"{k[:5]} {v:5.1f}" for k, v in vals.items()) + flag)

    print("\nWhich official Flexoki step each color is (exact = 0.0; anything above 1 is not a Flexoki value)")
    seen = {}
    for grp in g.values():
        for key, c in grp.items():
            if re.match(r"(Foreground|Background|Decoration)", key):
                seen.setdefault(c, key)
    for c in sorted(seen, key=lambda c: oklab(c)[0]):
        name, d = nearest(c)
        print(f"  {hexa(c)} = {name:12} distance {d:4.1f}   first used as {seen[c]}")


if __name__ == "__main__":
    files = sys.argv[1:] or sorted(str(p) for p in Path(__file__).resolve().parent.parent.glob("src/color-schemes/*.colors"))
    for f in files:
        report(f)
