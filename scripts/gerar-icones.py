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

Usage: scripts/gerar-icones.py <PVCA-Flexoki-v8 icon theme dir> [--lucide <dir of lucide-vue-next dist/esm/icons>]
       scripts/gerar-icones.py --so-gemeos     (only add the -symbolic twins to the committed icons)
(the generated files are committed; the source theme is not). With --lucide, the everyday icons in EXTRA
that the source lacks are added from Lucide, drawn the same way.
"""
import gzip
import os
import re
import shutil
import subprocess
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
    for ctx in CONTEXTS:  # no stale icons from an older source; apps/SIZE holds finished pictures nothing here can redraw
        shutil.rmtree(os.path.join(THEME, ctx), ignore_errors=True)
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


# Everyday icons the PVCA source lacks, so they stop falling through to another icon theme's style:
# theme name -> (context, Lucide icon). Written under both the plain and the -symbolic name, and only
# when the source has neither, so the source always wins.
EXTRA = {
    "edit-copy": ("actions", "copy"), "edit-cut": ("actions", "scissors"),
    "edit-undo": ("actions", "undo-2"), "edit-redo": ("actions", "redo-2"),
    "document-save": ("actions", "save"), "document-open": ("actions", "folder-open"),
    "document-new": ("actions", "file-plus"),
    "dialog-information": ("status", "info"), "dialog-error": ("status", "circle-x"),
    "user-trash": ("places", "trash-2"),
    "computer": ("devices", "monitor"), "input-keyboard": ("devices", "keyboard"),
    "input-mouse": ("devices", "mouse"), "printer": ("devices", "printer"),
    "camera-photo": ("devices", "camera"),
}
# Categories the source draws like another one (Education as Office, Utilities as System), told apart here.
OWN_CATEGORY = {"applications-education": "graduation-cap", "applications-utilities": "wrench",
                "applications-accessories": "wrench"}
# The wrapper of every source icon: 22 px cell, Lucide's 24 px drawing scaled to it, 1.5 px strokes.
WRAPPER = ('<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 22 22"><defs>'
           '<style id="current-color-scheme">.ColorScheme-Text{color:#CECDC3;} .ColorScheme-Highlight{color:#4385BE;}'
           '</style></defs><g id="glyph" class="ColorScheme-Text" fill="none" stroke="currentColor" stroke-width="1.5" '
           'stroke-linecap="round" stroke-linejoin="round"><g transform="scale(.916666667)" stroke-width="1.636363636">'
           '{body}\n</g></g></svg>')


def lucide_elements(path):
    """The SVG elements of a Lucide icon from its lucide-vue-next module (ISC), without the React-style keys."""
    out = []
    for tag, attrs in re.findall(r'\[\s*"(\w+)",\s*\{(.*?)\}\s*\]', open(path).read(), re.S):
        pairs = re.findall(r'(?:"([\w-]+)"|(\w+)):\s*"([^"]*)"', attrs)
        # A numeric or single-quoted value would not match above and vanish from the SVG; refuse instead.
        assert len(pairs) == len(re.findall(r'(?:"[\w-]+"|\w+):', attrs)), f"{path}: attribute not read: {attrs[:80]}"
        out.append(f'<{tag} ' + " ".join(f'{a or b}="{v}"' for a, b, v in pairs if (a or b) != "key") + " />")
    return "\n  ".join(out)


def add_extra(lucide_dir):
    added = 0
    for name, (ctx, lucide) in EXTRA.items():
        folder = os.path.join(THEME, ctx, "scalable")
        if os.path.exists(os.path.join(folder, name + ".svg")) or os.path.exists(os.path.join(folder, name + "-symbolic.svg")):
            continue
        svg = WRAPPER.replace("{body}", lucide_elements(os.path.join(lucide_dir, lucide + ".js")))  # not format(): CSS braces
        for suffix in ("", "-symbolic"):
            with open(os.path.join(folder, name + suffix + ".svg"), "w") as fh:
                fh.write(svg)
        added += 1
    return added


def redraw_categories(lucide_dir):
    for name, lucide in OWN_CATEGORY.items():
        svg = WRAPPER.replace("{body}", lucide_elements(os.path.join(lucide_dir, lucide + ".js")))
        for suffix in ("", "-symbolic"):
            with open(os.path.join(THEME, "categories/scalable", name + suffix + ".svg"), "w") as fh:
                fh.write(svg)


def add_symbolic_twins():
    """Give every plain-named icon its -symbolic twin. Plasma asks for the symbolic name: Kickoff's category list
    (Development, Graphics, ...) comes from .directory files that say Icon=applications-development-symbolic, and the
    source only has the plain names there, so those entries fell through to Breeze's filled icons."""
    added = 0
    for ctx in CONTEXTS:
        folder = os.path.join(THEME, ctx, "scalable")
        for f in sorted(os.listdir(folder)):
            twin = f[:-4] + "-symbolic.svg"
            if f.endswith(".svg") and not f.endswith("-symbolic.svg") and not os.path.exists(os.path.join(folder, twin)):
                shutil.copy(os.path.join(folder, f), os.path.join(folder, twin))
                added += 1
    return added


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


# Breeze paints some state marks (battery levels, network warning, bell dot) with fixed hues. The theme draws them with
# the color scheme's state colors instead, so they follow Flexoki in both schemes.
BREEZE_STATE_CLASS = {"#da4453": "ColorScheme-NegativeText", "#2abb9b": "ColorScheme-PositiveText",
                      "#fdbc4b": "ColorScheme-NeutralText", "#3daee9": "ColorScheme-Highlight",
                      "#fcfcfc": "ColorScheme-HighlightedText"}
FILL_HEX = re.compile(r"fill:\s*(#[0-9a-fA-F]{6})(?![0-9a-fA-F])")  # not the first six digits of an #rrggbbaa


def recolor_state_marks(root):
    for el in root.iter():
        style, attr = el.get("style", ""), el.get("fill", "").lower()
        m = FILL_HEX.search(style)
        hexa = m[1].lower() if m else attr
        if hexa not in BREEZE_STATE_CLASS:
            continue
        if m:
            el.set("style", FILL_HEX.sub("fill:currentColor", style, count=1))
        else:
            el.set("fill", "currentColor")
        el.set("class", (el.get("class", "") + " " + BREEZE_STATE_CLASS[hexa]).strip())


def write_style_icons():
    ET.register_namespace("", SVG)
    os.makedirs(STYLE_ICONS, exist_ok=True)
    count = 0
    for name in STYLE_FILES:
        root = ET.fromstring(gzip.open(os.path.join(BREEZE_STYLE_ICONS, name + ".svgz")).read())
        recolor_state_marks(root)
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
    if sys.argv[1:] == ["--so-gemeos"]:  # only the twins, on the committed icons (no source theme needed)
        print(f"{add_symbolic_twins()} symbolic twins added")
        sys.exit()
    count = write_theme(sys.argv[1])
    extra = 0
    if "--lucide" in sys.argv:
        lucide_dir = sys.argv[sys.argv.index("--lucide") + 1]
        extra = add_extra(lucide_dir)
        redraw_categories(lucide_dir)
    twins = add_symbolic_twins()
    subprocess.run([sys.executable, os.path.join(REPO, "scripts/gerar-icones-de-app.py")], check=True)  # write_theme wiped the tiles
    print(f"icon theme: {count} icons + {extra} extra + {twins} symbolic twins; Plasma Style: {write_style_icons()} elements")
