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


# Row and open-icon files (scripts/gerar-itens.py) name their tiles by state or side: hover-topleft, south-active-tab-hint-top-margin.
ITEM = re.compile(rf'\bid="((?:[a-z+]+-)+(?:{PARTS})|(?:[a-z]+-)*hint-[a-z-]+)"')
ITEM_FILES = {"widgets/viewitem.svgz", "widgets/tabbar.svgz", "widgets/tasks.svgz"}


def ids(path):
    pattern = ITEM if path.as_posix().endswith(tuple(ITEM_FILES)) else WANTED
    return set(pattern.findall(gzip.decompress(path.read_bytes()).decode()))


fail = 0
files = sorted(THEME.rglob("*.svgz"))
for f in files:
    rel = f.relative_to(THEME)
    ref = BREEZE / rel
    if not ref.exists():
        print(f"{rel}: no Breeze counterpart")
        fail = 1
        continue
    # Plasma sizes a tile by its drawing, and a stroke makes that larger than the tile: seams in corners, gaps in edges.
    if rel.parts[0] != "icons" and "stroke=" in gzip.decompress(f.read_bytes()).decode():
        print(f"{rel}: a tile is stroked, draw the line as a filled shape")
        fail = 1
    missing = ids(ref) - ids(f)
    if rel.as_posix() == "widgets/tasks.svgz":  # tiles wider than the margins: a prefix with no hint shrinks its icon
        drawing = gzip.decompress(f.read_bytes()).decode()
        for prefix in (t[:-8] for t in ids(f) if t.endswith("-topleft")):
            # Breeze 6.8.2's margins (left and right, top and bottom); our dock reads them too.
            across, along = (4, 4) if prefix == "normal" else (3, 4) if prefix.startswith(("east-", "west-")) else (4, 3)
            for side, length, want in (("left", "width", across), ("right", "width", across), ("top", "height", along), ("bottom", "height", along)):
                if not re.search(rf'id="{prefix}-hint-{side}-margin"[^>]* {length}="{want}"', drawing):
                    print(f"{rel}: {prefix}-hint-{side}-margin is missing or is not {want} px")
                    fail = 1
    if missing:
        print(f"{rel}: missing {' '.join(sorted(missing))}")
        fail = 1
# The dock plate and the popup frames are one surface: ShellMaterial.barOpacity must be the opacity of the frame's
# center fill (the 1 px edge lines carry their own, lower one).
qml = ROOT / "src/plasma/plasmoids/org.pvca.flexokidock/contents/ui/ShellMaterial.qml"
frame = THEME / "dialogs/background.svgz"
if not qml.exists() or not frame.exists():
    print(f"cannot compare the dock opacity: {qml if not qml.exists() else frame} is missing")
    fail = 1
else:
    bar = re.search(r"barOpacity:\s*([0-9.]+)", qml.read_text())
    center = re.search(r'id="center"[^>]*>\s*<rect\b([^>]*)>', gzip.decompress(frame.read_bytes()).decode())
    op = re.search(r'\bopacity="([0-9.]+)"', center[1]) if center else None
    fill = float(op[1]) if op else 1.0  # no opacity attribute: a solid frame
    if not bar or not center or abs(float(bar[1]) - fill) > 1e-6:
        print(f"dock barOpacity {bar and bar[1]} differs from the center fill of {frame.relative_to(THEME)} ({fill if center else 'not found'})")
        fail = 1
print(f"{len(files)} files checked, {'FAIL' if fail else 'ok'}")
sys.exit(fail)
