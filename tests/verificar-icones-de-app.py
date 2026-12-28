#!/usr/bin/env python3
"""Check the application icons, and the folders written by scripts/gerar-icones-de-app.py.

No screen needed. Fails when: an SVG does not parse or draws outside its 64 px grid; a folder's glyph (paper white)
has less than 3:1 contrast against the lightest part of the glass it lies on (WCAG 1.4.11 for graphics); index.theme does not
list a folder that exists, or the line install.sh edits (Inherits=breeze,hicolor) changed; an icon name the KDE
apps ask for is missing; a folder has no line icon for small sizes (sidebars), or either section reaches into the
other's sizes; an application picture is missing in a size, is not that size, or has a corner or a plate edge out of the
family; or the dark theme has other sizes than the light one, or a name it lacks. That our names do not answer for longer ones is checked in verificar-instalacao.sh.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET

from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEME = os.path.join(REPO, "src/icons/flexoki-rams")
DARK = THEME + "-dark"
PAPER = "#FFFCF0"
# What the dock launchers and the file manager ask for (checked with the .desktop files on Fedora 44).
NEEDED_APPS = ["preferences-system", "org.kde.dolphin", "plasmadiscover", "utilities-terminal", "kwrite",
               "org.kde.konsole", "org.kde.kate", "kate", "org.kde.spectacle", "okular", "gwenview", "utilities-system-monitor"]
NEEDED_TWINS = ["utilities-terminal-symbolic", "kate-symbolic", "folder-music-symbolic", "folder-documents-symbolic"]
NEEDED_PLACES = ["folder-documents", "folder-download", "folder-music", "folder-pictures", "folder-videos",
                 "user-desktop", "inode-directory", "folder", "user-home", "user-trash", "folder-remote"]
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


places = os.path.join(THEME, "places-color/scalable")
pictures, sizes_of = {}, {}
for theme in (THEME, DARK):
    index = open(os.path.join(theme, "index.theme")).read()
    sizes = sorted(int(d) for d in os.listdir(os.path.join(theme, "apps")) if d.isdigit())
    sizes_of[theme] = sizes
    names = pictures[theme] = {f for n in sizes for f in os.listdir(os.path.join(theme, f"apps/{n}"))}
    for n in sizes:
        if f"apps/{n}" not in re.search(r"^Directories=(.*)$", index, re.M).group(1).split(",") or f"[apps/{n}]\nSize={n}\n" not in index:
            bad(f"{os.path.basename(theme)}: index.theme does not list apps/{n}")
        for f in sorted(names):
            path = os.path.join(theme, f"apps/{n}", f)
            if not os.path.exists(path):  # or a link to nothing
                bad(f"missing {os.path.relpath(path, REPO)}")
                continue
            alpha = Image.open(path).convert("RGBA").getchannel("A")
            low, high = round(n * 10 / 512), round(n * 502 / 512)  # the plate, docs/ICON-STANDARD.md
            box = alpha.point(lambda a: 255 * (a >= 128)).getbbox()
            if alpha.size != (n, n) or not box or max(abs(a - b) for a, b in zip(box, (low, low, high, high))) > 1 or alpha.getpixel((0, 0)) > 40:
                bad(f"{os.path.relpath(path, REPO)}: {alpha.size}, plate at {box}")
if sizes_of[DARK] != sizes_of[THEME]:
    bad(f"sizes differ: light {sizes_of[THEME]}, dark {sizes_of[DARK]}")
if extra := pictures[DARK] - pictures[THEME]:
    bad(f"only in the dark theme: {sorted(extra)}")
if "\nInherits=flexoki-rams\n" not in open(os.path.join(DARK, "index.theme")).read():
    bad("the dark theme does not inherit the light one")
for name in ("application-octet-stream", "audio-mpeg", "video-mp4"):
    if os.path.exists(os.path.join(THEME, "actions/scalable", f"{name}.svg")):
        bad(f"{name}: a line drawing would stand among the colored file icons")
for name in NEEDED_APPS:
    if name + ".png" not in pictures[THEME]:
        bad(f"missing app icon {name}")
for name in NEEDED_PLACES:
    if not os.path.exists(os.path.join(places, name + ".svg")):
        bad(f"missing folder {name}")

twins = os.path.join(THEME, "apps-symbolic/scalable")
for name in NEEDED_TWINS:
    if not os.path.exists(os.path.join(twins, name + ".svg")):
        bad(f"missing symbolic twin {name}")
small = os.path.join(THEME, "places-small/scalable")
if set(os.listdir(small)) != set(os.listdir(places)):
    bad(f"places-small and places-color differ: {sorted(set(os.listdir(small)) ^ set(os.listdir(places)))}")
for name in os.listdir(places):
    if twice := [c for c in ("actions", "categories", "devices", "places", "status") if os.path.exists(os.path.join(THEME, c, "scalable", name))]:
        bad(f"{twice[0]}/{name} would beat the folder at 32 to 64 px")

def over(top, opacity, below):
    """The color of a translucent layer over an opaque one."""
    mix = (round(int(top[i:i + 2], 16) * opacity + int(below[i:i + 2], 16) * (1 - opacity)) for i in (1, 3, 5))
    return "#" + "".join(f"{v:02X}" for v in mix)


for f in sorted(os.listdir(places)):
    root = check_svg(os.path.join(places, f))
    if root is None:
        continue
    first = {g.get("id"): (g[0].get("stop-color"), float(g[0].get("stop-opacity"))) for g in root.iter() if g.tag.endswith("Gradient")}
    # The lightest the glass front gets under the glyph: its top, over the paper sheet and below the sheen.
    front = over(*first["sheen"], over(*first["front"], PAPER))
    if contrast(PAPER, front) < 3:
        bad(f"places-color/{f}: glyph contrast {contrast(PAPER, front):.2f}:1 against {front} is under 3:1")

index = open(os.path.join(THEME, "index.theme")).read()
if "\nInherits=breeze,hicolor\n" not in index:
    bad("index.theme: the Inherits=breeze,hicolor line install.sh edits is gone")
dirs = re.search(r"^Directories=(.*)$", index, re.M).group(1).split(",")
for d in dirs:
    if not os.path.isdir(os.path.join(THEME, d)):
        bad(f"index.theme: lists {d}, which does not exist")
for d in ("places-color/scalable", "places-small/scalable", "apps-symbolic/scalable"):
    if d not in dirs:
        bad(f"index.theme: {d} is not in Directories")
    section = re.search(rf"\[{re.escape(d)}\]\n((?:.+\n?)*)", index)
    if not section:
        bad(f"index.theme: no [{d}] section")
    elif d == "places-color/scalable" and int(re.search(r"MinSize=(\d+)", section.group(1)).group(1)) < 32:
        bad("index.theme: the folder section allows sizes under 32 px, which would replace the symbolic sidebar icons")
    elif d == "places-small/scalable" and int(re.search(r"MaxSize=(\d+)", section.group(1)).group(1)) > 31:
        bad("index.theme: the small section reaches 32 px, where the blue folders start")

print("FAIL" if failures else f"ok: {len(pictures[THEME])} app icon names, {len(pictures[DARK])} of them redrawn for the dark, {len(os.listdir(places))} folders")
sys.exit(1 if failures else 0)
