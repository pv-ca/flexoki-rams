#!/usr/bin/env python3
"""Build Flexoki-Rams symbolic icons from Paulo's PVCA-Flexoki icon theme (Lucide, ISC, adapted
to Flexoki on a 22 px grid with 1.5 px rounded strokes).

Writes, from that one source, so the tray, panel and apps agree:
  1. the icon theme src/icons/flexoki-rams/: its symbolic contexts (actions, categories, devices,
     places, status) copied as they are; install.sh makes it inherit the user's current icon
     theme, so application icons stay theirs;
  2. the Plasma Style's icons/*.svgz, which Plasma prefers over the icon theme in the tray: each
     element whose name the source has is redrawn with that icon; the others keep Breeze's
     artwork, copied from the installed default style, so no tray icon goes missing.

Usage: scripts/gerar-icones.py <PVCA-Flexoki-v8 icon theme dir>
(the generated files are committed; the source theme is not).
"""
import gzip
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BREEZE_STYLE_ICONS = "/usr/share/plasma/desktoptheme/default/icons"
THEME = os.path.join(REPO, "src/icons/flexoki-rams")
STYLE_ICONS = os.path.join(REPO, "src/plasma/desktoptheme/flexoki-rams/icons")
CONTEXTS = {"actions": "Actions", "categories": "Categories", "devices": "Devices",
            "places": "Places", "status": "Status"}
STYLE_FILES = ["audio", "battery", "network", "notification", "preferences", "system"]
# Full-color folder names: a line glyph here would replace the Desktop folder in file managers.
# The -symbolic variants stay.
FOLDER_NAMES = {"user-desktop.svg"}
SVG = "http://www.w3.org/2000/svg"
NUM = r"(-?[\d.]+)"


def write_theme(src):
    for need in [os.path.join(src, c, "scalable") for c in CONTEXTS] + [os.path.join(src, "LICENSE-Lucide")]:
        assert os.path.exists(need), f"missing in the source theme: {need}"
    shutil.rmtree(THEME, ignore_errors=True)  # no stale icons from an older source
    count = 0
    for ctx in CONTEXTS:
        shutil.copytree(os.path.join(src, ctx, "scalable"), os.path.join(THEME, ctx, "scalable"),
                        ignore=lambda d, names: [n for n in names if n in FOLDER_NAMES])
        count += len(os.listdir(os.path.join(THEME, ctx, "scalable")))
    for f in ("LICENSE-Lucide", "lucide-source.json"):
        shutil.copy(os.path.join(src, f), THEME)
    sections = "".join(f"\n[{c}/scalable]\nSize=22\nMinSize=16\nMaxSize=64\nContext={n}\nType=Scalable\n"
                       for c, n in CONTEXTS.items())
    with open(os.path.join(THEME, "index.theme"), "w") as fh:
        fh.write("[Icon Theme]\nName=Flexoki-Rams\n"
                 "Comment=Flexoki-Rams symbolic icons (Lucide, adapted to Flexoki), over the user's icon theme\n"
                 "Inherits=breeze,hicolor\nDirectories=" + ",".join(f"{c}/scalable" for c in CONTEXTS)
                 + "\nFollowsColorScheme=true\n" + sections)
    return count


def source_icon(name):
    """The theme file for a Plasma Style element name, or None."""
    name = re.sub(r"^\d+-\d+-", "", name)  # size variants such as 16-16-audio-volume-low
    for ctx in CONTEXTS:
        for candidate in (name, name + "-symbolic"):
            path = os.path.join(THEME, ctx, "scalable", candidate + ".svg")
            if os.path.exists(path):
                return path
    return None


def cell_of(el):
    """The element's invisible full-size box, as (x, y, size), from a rect or a box-shaped path."""
    for c in el.iter():
        tag = c.tag.split("}")[-1]
        invisible = c.get("fill") == "none" or "fill:none" in (c.get("style") or "") or c.get("opacity") == "0"
        if not invisible:
            continue
        d = (c.get("d") or "").strip()
        if tag == "rect" and c.get("width") and c.get("width") == c.get("height"):
            return float(c.get("x", 0)), float(c.get("y", 0)), float(c.get("width"))
        if tag == "path":
            m = re.fullmatch(r"0?h([\d.]+)v\1h-\1z", d)  # Breeze: box at the origin, no "m"
            if m:
                return 0.0, 0.0, float(m[1])
            for pattern in (rf"m{NUM}[ ,]{NUM}h{NUM}v{NUM}h-?[\d.]+z", rf"m{NUM}[ ,]{NUM}v{NUM}h{NUM}v-?[\d.]+z"):
                m = re.fullmatch(pattern, d)
                if m and abs(float(m[3])) == abs(float(m[4])):
                    return float(m[1]), float(m[2]), abs(float(m[3]))
    return None


def write_style_icons():
    ET.register_namespace("", SVG)
    os.makedirs(STYLE_ICONS, exist_ok=True)
    count = 0
    for name in STYLE_FILES:
        root = ET.fromstring(gzip.open(os.path.join(BREEZE_STYLE_ICONS, name + ".svgz")).read())
        for g in root.findall(f"{{{SVG}}}g"):
            path, cell = source_icon(g.get("id", "")), cell_of(g)
            if not path or cell is None:
                continue
            x, y, size = cell
            icon = ET.parse(path).getroot()
            for child in list(g):
                g.remove(child)
            ET.SubElement(g, f"{{{SVG}}}rect", x=f"{x:g}", y=f"{y:g}", width=f"{size:g}", height=f"{size:g}", fill="none")
            placed = ET.SubElement(g, f"{{{SVG}}}g", transform=f"translate({x:g} {y:g}) scale({size / 22:g})")
            assert icon.get("viewBox") == "0 0 22 22", path
            for c in icon.iter():
                c.attrib.pop("id", None)  # one "glyph" per icon would repeat ids across the file
            placed.extend(c for c in icon if c.tag != f"{{{SVG}}}defs")  # the glyph group carries its class
            count += 1
        with gzip.GzipFile(os.path.join(STYLE_ICONS, name + ".svgz"), "wb", mtime=0) as fh:
            fh.write(ET.tostring(root))
    return count


if __name__ == "__main__":
    print(f"icon theme: {write_theme(sys.argv[1])} icons; Plasma Style: {write_style_icons()} elements")
