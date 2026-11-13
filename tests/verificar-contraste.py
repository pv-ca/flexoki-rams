#!/usr/bin/env python3
"""Check text contrast in KDE .colors files (WCAG 2 ratio).

Every Foreground* color of each [Colors:*] group is checked against that group's
BackgroundNormal and BackgroundAlternate: 4.5:1 for text, 3:1 for ForegroundInactive
(secondary and disabled text). Prints each failure; exits 1 if there is any.

Usage: tests/verificar-contraste.py src/color-schemes/*.colors
"""
import configparser, sys

MIN_TEXT, MIN_INACTIVE = 4.5, 3.0


def luminance(rgb):
    c = [x / 255 for x in rgb]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check(path):
    cfg = configparser.ConfigParser(interpolation=None, strict=False)
    cfg.optionxform = str
    cfg.read(path)
    failures = 0
    for group in (s for s in cfg.sections() if s.startswith("Colors:")):
        sec = cfg[group]
        bgs = {k: tuple(map(int, sec[k].split(","))) for k in ("BackgroundNormal", "BackgroundAlternate") if k in sec}
        for key in (k for k in sec if k.startswith("Foreground")):
            minimum = MIN_INACTIVE if key == "ForegroundInactive" else MIN_TEXT
            fg = tuple(map(int, sec[key].split(",")))
            for bg_key, bg in bgs.items():
                r = ratio(fg, bg)
                if r < minimum:
                    failures += 1
                    print(f"FAIL {path} [{group}] {key} on {bg_key}: {r:.2f} (min {minimum})")
    return failures


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    total = sum(check(p) for p in sys.argv[1:])
    print(f"{total} failure(s) in {len(sys.argv) - 1} file(s)")
    sys.exit(1 if total else 0)
