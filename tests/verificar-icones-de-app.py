#!/usr/bin/env python3
"""Check the application icons, and the folders, file sheets and glass plates written by scripts/gerar-icones-de-app.py.

No screen needed. Fails when: a settings page, device or emblem name is missing; an SVG does not parse or draws outside its 64 px grid; a folder's, file's or plate's glyph (paper
white) has less than 3:1 contrast against the lightest part of the glass it lies on (WCAG 1.4.11 for graphics); index.theme does not
list a folder that exists, or the line install.sh edits (Inherits=breeze,hicolor) changed; an icon name the KDE
apps ask for is missing; a file type or folder name Breeze has is missing, or a line drawing of it would beat the sheet; a folder
or file has no line icon for small sizes (sidebars), or either section reaches into the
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
for name in NEEDED_APPS:
    if name + ".png" not in pictures[THEME]:
        bad(f"missing app icon {name}")
breeze_places = "/usr/share/icons/breeze/places"
if os.path.isdir(breeze_places):
    for size in os.listdir(breeze_places):
        for f in os.listdir(os.path.join(breeze_places, size)):
            drawing = os.path.basename(os.path.realpath(os.path.join(breeze_places, size, f)))
            folders = ("folder", "user-home", "user-desktop", "user-trash", "network-workgroup", "inode-directory")
            if f.startswith("start-here") or not (f.endswith(".svg") and (
                    f.startswith("folder") or drawing.startswith("folder") or drawing[:-4] in folders)):
                continue
            where = [("apps-symbolic", "actions", "categories", "devices", "places", "status")] if f.endswith("-symbolic.svg") else [("places-color",), ("places-small",)]
            for choices in where:
                if not any(os.path.isfile(os.path.join(THEME, c, "scalable", f)) for c in choices):
                    bad(f"Breeze folder name without ours under {'/'.join(choices)}: {f}")
for d in ("places-color", "places-small", "apps-symbolic"):
    if taken := sorted(f for f in os.listdir(os.path.join(THEME, d, "scalable")) if f.startswith("start-here")):
        bad(f"{d}: the launcher icon was replaced by a folder: {taken}")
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

sheets = os.path.join(THEME, "mimetypes-color/scalable")
lines = os.path.join(THEME, "mimetypes-small/scalable")
typed = set(os.listdir(sheets))
if set(os.listdir(lines)) != typed:
    bad(f"mimetypes-small and mimetypes-color differ: {sorted(set(os.listdir(lines)) ^ typed)[:10]}")
breeze = "/usr/share/icons/breeze/mimetypes"
if os.path.isdir(breeze):  # inode-directory links out of mimetypes: it is a folder, checked above
    wanted = {f for size in os.listdir(breeze) for f in os.listdir(os.path.join(breeze, size))
              if f.endswith(".svg") and "/mimetypes/" in os.path.realpath(os.path.join(breeze, size, f))}
    if missing := sorted(wanted - typed):
        bad(f"{len(missing)} file type names of Breeze have no sheet: {missing[:10]}")
else:
    print("skip: Breeze is not installed, file type names not compared")
if folders := sorted(typed & set(os.listdir(places))):
    bad(f"drawn both as folder and as file sheet: {folders}")
for d in (lines, small):
    for f in sorted(os.listdir(d)):
        if os.path.isfile(path := os.path.join(d, f)) and not os.path.islink(path):
            try:
                ET.parse(path)
            except ET.ParseError as e:
                bad(f"{os.path.relpath(path, THEME)}: does not parse ({e})")
for d in (sheets, lines, places, small, twins):
    if broken := sorted(f for f in os.listdir(d) if not os.path.isfile(os.path.join(d, f))):
        bad(f"{os.path.basename(os.path.dirname(d))}: links to nothing: {broken[:10]}")
for c in ("actions", "categories", "devices", "places", "status"):
    if twice := sorted(f for f in typed if os.path.exists(os.path.join(THEME, c, "scalable", f))):
        bad(f"{c}: line drawings would beat the file sheets: {twice[:10]}")


sys.path.insert(0, os.path.join(REPO, "scripts"))
sys.dont_write_bytecode = True
from placas import KEPT, SETTINGS

plates = []
for group, dirs in (("preferences", ("preferences-color", "preferences-small")), ("devices", ("devices-color", "devices-small")),
                    ("emblems", ("emblems",))):
    paths = [os.path.join(THEME, d, "scalable") for d in dirs]
    have = set(os.listdir(paths[0]))
    for d in paths[1:]:
        if set(os.listdir(d)) != have:
            bad(f"{group}: small and color differ: {sorted(set(os.listdir(d)) ^ have)[:10]}")
    for d in paths:
        for f in sorted(os.listdir(d)):
            path = os.path.join(d, f)
            if not os.path.isfile(path):
                bad(f"{os.path.relpath(path, THEME)}: links to nothing")
            elif not os.path.islink(path):
                plates.append(path)
    for c in ("actions", "categories", "devices", "places", "status"):
        if twice := sorted(f for f in have if os.path.exists(os.path.join(THEME, c, "scalable", f))):
            bad(f"{c}: line drawings would beat the plates: {twice[:10]}")
    if os.path.isdir("/usr/share/icons/breeze"):
        symbols = {f for c in ("actions", "status") for _, _, fs in os.walk(f"/usr/share/icons/breeze/{c}") for f in fs}
        if taken := sorted(have & symbols):
            bad(f"{group}: menu symbols drawn as plates: {taken[:10]}")
    if group == "preferences":
        if missing := sorted(n for n in SETTINGS if f"{n}.svg" not in have):
            bad(f"settings pages without a plate: {missing}")
    if group != "preferences" and os.path.isdir("/usr/share/icons/breeze"):
        def names(context):
            root = f"/usr/share/icons/breeze/{context}"
            found = {}  # the 64 px drawing answers for a name, as in the generator
            for size in sorted(os.listdir(root), key=lambda d: (d != "64", d != "32", d != "22", d)):
                for f in os.listdir(os.path.join(root, size)):
                    if f.endswith(".svg"):
                        found.setdefault(f, os.path.basename(os.path.realpath(os.path.join(root, size, f)))[:-4])
            return found

        elsewhere = {os.path.splitext(f)[0] + ".svg" for d in ("apps/64", "preferences-color/scalable", "places-color/scalable",
                     "mimetypes-color/scalable") for f in os.listdir(os.path.join(THEME, d))}
        if missing := sorted(f for f, drawn_as in names(group).items() if not f.endswith(("-symbolic.svg", "-rtl.svg"))
                             and f not in symbols and drawn_as not in KEPT and f not in have | elsewhere):
            bad(f"Breeze {group} names without ours: {missing[:10]}")


def over(top, opacity, below):
    """The color of a translucent layer over an opaque one."""
    mix = (round(int(top[i:i + 2], 16) * opacity + int(below[i:i + 2], 16) * (1 - opacity)) for i in (1, 3, 5))
    return "#" + "".join(f"{v:02X}" for v in mix)


drawn = [p for f in sorted(os.listdir(places)) if not os.path.islink(p := os.path.join(places, f))]
drawn += sorted(p for f in typed if os.path.isfile(p := os.path.join(sheets, f)) and not os.path.islink(p))
drawn += plates
for path in drawn:
    root = check_svg(path)
    if root is None:
        continue
    with open(path) as svg:  # no stylesheet in these files, so Qt would draw it black
        if "currentColor" in svg.read():
            bad(f"{os.path.relpath(path, THEME)}: uses currentColor")
    first = {g.get("id"): (g[0].get("stop-color"), float(g[0].get("stop-opacity"))) for g in root.iter() if g.tag.endswith("Gradient")}
    if root.find(".//*[@id='star']") is not None:  # the rating stars carry no glyph on glass
        continue
    # The lightest the glass front gets under the glyph: its top, over the paper sheet and below the sheen.
    front = over(*first["front"], PAPER)
    if "sheen" in first:  # the plates below 32 px and the emblems have none
        front = over(*first["sheen"], front)
    if contrast(PAPER, front) < 3:
        bad(f"{os.path.relpath(path, THEME)}: glyph contrast {contrast(PAPER, front):.2f}:1 against {front} is under 3:1")

index = open(os.path.join(THEME, "index.theme")).read()
if "\nInherits=breeze,hicolor\n" not in index:
    bad("index.theme: the Inherits=breeze,hicolor line install.sh edits is gone")
dirs = re.search(r"^Directories=(.*)$", index, re.M).group(1).split(",")
for d in dirs:
    if not os.path.isdir(os.path.join(THEME, d)):
        bad(f"index.theme: lists {d}, which does not exist")
for d in ("places-color/scalable", "places-small/scalable", "mimetypes-color/scalable", "mimetypes-small/scalable",
          "preferences-color/scalable", "preferences-small/scalable", "devices-color/scalable", "devices-small/scalable",
          "emblems/scalable", "apps-symbolic/scalable"):
    if d not in dirs:
        bad(f"index.theme: {d} is not in Directories")
    section = re.search(rf"\[{re.escape(d)}\]\n((?:.+\n?)*)", index)
    if not section:
        bad(f"index.theme: no [{d}] section")
    elif d.endswith("-color/scalable") and int(re.search(r"MinSize=(\d+)", section.group(1)).group(1)) < 32:
        bad(f"index.theme: [{d}] allows sizes under 32 px, which would replace the line icons")
    elif d.endswith("-small/scalable") and int(re.search(r"MaxSize=(\d+)", section.group(1)).group(1)) > 31:
        bad(f"index.theme: [{d}] reaches 32 px, where the glass drawings start")

print("FAIL" if failures else f"ok: {len(pictures[THEME])} app icon names, {len(pictures[DARK])} of them redrawn for the dark, {len(os.listdir(places))} folders, {len(typed)} file type names")
sys.exit(1 if failures else 0)
