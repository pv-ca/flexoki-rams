#!/usr/bin/env python3
"""Check that every generated frame SVG keeps the element IDs Plasma reads from Breeze's.

A missing ID makes Plasma fall back to drawing nothing for that part, so the
frame, mask, shadow and hint IDs must match Breeze's file for file. Exits 1 on any gap.

Usage: tests/verificar-molduras.py [theme_dir] [breeze_dir]
"""
import gzip
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "src/plasma/desktoptheme/flexoki-rams"
BREEZE = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/usr/share/plasma/desktoptheme/default")
PARTS = r"(?:top|bottom)(?:left|right)?|left|right|center"
WANTED = re.compile(rf'\bid="((?:mask-|shadow-|thick-)?(?:{PARTS})|(?:shadow-|thick-)?hint-[a-z-]+)"')


def ids(path):
    return set(WANTED.findall(gzip.decompress(path.read_bytes()).decode()))


fail = 0
files = sorted(THEME.rglob("*.svgz"))
for f in files:
    rel = f.relative_to(THEME)
    ref = BREEZE / rel
    if not ref.exists():
        print(f"{rel}: no Breeze counterpart")
        fail = 1
        continue
    missing = ids(ref) - ids(f)
    if missing:
        print(f"{rel}: missing {' '.join(sorted(missing))}")
        fail = 1
print(f"{len(files)} files checked, {'FAIL' if fail else 'ok'}")
sys.exit(fail)
