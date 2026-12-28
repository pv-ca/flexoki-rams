#!/usr/bin/env python3
"""Check that the Plasma Style tray icons paint Breeze's state marks with the color scheme, not fixed hues.

scripts/gerar-icones.py swaps Breeze's fixed state fills (#da4453 and friends) for currentColor plus a ColorScheme-*
class. This fails when one of those hues is back in a drawn element of icons/*.svgz, or when no icon has a state class
on a currentColor fill (the recolor silently stopped running).

Usage: tests/verificar-icones-estado.py
"""
import gzip
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ICONS = Path(__file__).resolve().parent.parent / "src/plasma/desktoptheme/flexoki-rams/icons"
FIXED = {"#da4453", "#2abb9b", "#fdbc4b", "#3daee9", "#fcfcfc"}
FILL = re.compile(r"fill:\s*([^;\s]+)")
STATE_CLASS = re.compile(r"ColorScheme-(?:(?:Negative|Positive|Neutral)Text|Highlight(?:edText)?)\b")


def main():
    bad, with_class = [], 0
    for f in sorted(ICONS.glob("*.svgz")):
        for el in ET.fromstring(gzip.decompress(f.read_bytes())).iter():
            fill = (FILL.search(el.get("style", "")) or [None, el.get("fill", "")])[1].lower()
            if fill in FIXED:
                bad.append(f"{f.name}: fixed fill {fill} on <{el.tag.split('}')[-1]}>")
            if STATE_CLASS.search(el.get("class", "")) and fill == "currentcolor":
                with_class += 1
    if not with_class:
        bad.append("no tray icon carries a state class: the recolor did not run")
    print("\n".join(bad) or f"ok: {with_class} state marks follow the color scheme")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
