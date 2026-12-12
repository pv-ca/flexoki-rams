#!/usr/bin/env python3
"""Check the application tiles and folders written by scripts/gerar-icones-de-app.py.

No screen needed. Fails when: an SVG does not parse or draws outside its 64 px grid; a tile's glyph (paper white)
has less than 3:1 contrast against the lighter end of its gradient (WCAG 1.4.11 for graphics); index.theme does not
list a folder that exists, or the line install.sh edits (Inherits=breeze,hicolor) changed; an icon name the KDE
apps ask for is missing; the folder sections allow small sizes, which would hide the symbolic sidebar icons.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEME = os.path.join(REPO, "src/icons/flexoki-rams")
PAPER = "#FFFCF0"
# What the dock launchers and the file manager ask for (checked with the .desktop files on Fedora 44).
NEEDED_APPS = ["flexoki-rams-preferences-system", "org.kde.dolphin", "plasmadiscover", "utilities-terminal", "kwrite"]
# Tile names that are the prefix of many Breeze names (KIconLoader shortens unknown names to a prefix inside one theme).
FORBIDDEN_APPS = ["preferences-system", "systemsettings", "kontact"]
NEEDED_TWINS = ["utilities-terminal-symbolic", "kate-symbolic", "folder-music-symbolic", "folder-documents-symbolic"]
NEEDED_PLACES = ["folder-documents", "folder-download", "folder-music", "folder-pictures", "folder-videos",
                 "user-desktop", "inode-directory"]
# Names the sidebar and menus use; a colored copy would replace their symbolic icons (see FOLDERS in the generator).
FORBIDDEN_PLACES = ["folder", "user-home", "folder-network", "folder-recent", "folder-open-recent"]
failures = []


def bad(msg):
    failures.append(msg)
    print("FAIL", msg)


def luminance(hex_color):
    c = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check_svg(path):
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        return bad(f"{path}: does not parse ({e})")
    if root.get("viewBox") != "0 0 64 64":
        bad(f"{path}: viewBox is {root.get('viewBox')}, expected 0 0 64 64")
    for el in root.iter():
        for attr in ("x", "y", "width", "height"):
            v = el.get(attr)
            if v and el.tag.endswith("rect") and not 0 <= float(v) <= 64:
                bad(f"{path}: {attr}={v} is outside the grid")
    return root


apps = os.path.join(THEME, "apps/scalable")
places = os.path.join(THEME, "places-color/scalable")
for name in NEEDED_APPS:
    if not os.path.exists(os.path.join(apps, name + ".svg")):
        bad(f"missing app tile {name}")
for name in NEEDED_PLACES:
    if not os.path.exists(os.path.join(places, name + ".svg")):
        bad(f"missing folder {name}")

for name in FORBIDDEN_APPS:
    if os.path.exists(os.path.join(apps, name + ".svg")):
        bad(f"apps/{name}.svg must not exist: it would answer about 28 Breeze names that start with it")
twins = os.path.join(THEME, "apps-symbolic/scalable")
for name in NEEDED_TWINS:
    if not os.path.exists(os.path.join(twins, name + ".svg")):
        bad(f"missing symbolic twin {name}")
for name in FORBIDDEN_PLACES:
    if os.path.exists(os.path.join(places, name + ".svg")):
        bad(f"places-color/{name}.svg must not exist: KIconLoader would use it for the sidebar icons")

for f in sorted(os.listdir(apps)):
    root = check_svg(os.path.join(apps, f))
    if root is None:
        continue
    stops = [s.get("stop-color") for s in root.iter() if s.tag.endswith("stop")]
    if stops and contrast(PAPER, stops[0]) < 3:  # stops[0] is the lighter end
        bad(f"apps/{f}: glyph contrast {contrast(PAPER, stops[0]):.2f}:1 against {stops[0]} is under 3:1")
for f in sorted(os.listdir(places)):
    root = check_svg(os.path.join(places, f))
    stops = [s.get("stop-color") for s in root.iter() if s.tag.endswith("stop")] if root is not None else []
    if stops and contrast(PAPER, stops[0]) < 3:
        bad(f"places-color/{f}: glyph contrast {contrast(PAPER, stops[0]):.2f}:1 against {stops[0]} is under 3:1")

index = open(os.path.join(THEME, "index.theme")).read()
if "\nInherits=breeze,hicolor\n" not in index:
    bad("index.theme: the Inherits=breeze,hicolor line install.sh edits is gone")
dirs = re.search(r"^Directories=(.*)$", index, re.M).group(1).split(",")
for d in ("apps/scalable", "places-color/scalable", "apps-symbolic/scalable"):
    if d not in dirs:
        bad(f"index.theme: {d} is not in Directories")
    section = re.search(rf"\[{re.escape(d)}\]\n((?:.+\n?)*)", index)
    if not section:
        bad(f"index.theme: no [{d}] section")
    elif d.startswith("places") and int(re.search(r"MinSize=(\d+)", section.group(1)).group(1)) < 32:
        bad("index.theme: the folder section allows sizes under 32 px, which would replace the symbolic sidebar icons")

print("FAIL" if failures else f"ok: {len(os.listdir(apps))} app tiles, {len(os.listdir(places))} folders")
sys.exit(1 if failures else 0)
