#!/usr/bin/env python3
"""Draw the Flexoki-Rams folders, file type sheets, glass plates and line twins (the "Eden geometry" of DESIGN.md Q5).

The KDE applications have finished pictures in apps/SIZE (src/icons/README.md), which this script only lists in
index.theme. Folders: a Flexoki blue glass folder with the glyph of
its kind from 32 px up, the glyph alone as a line icon below that (sidebars). Brand apps (Firefox and the like) keep their own icons.
File types: a sheet of colored glass with the glyph of its family (scripts/tipos_de_arquivo.py), under every name
Breeze answers for, and the glyph alone below 32 px. The names come from the installed Breeze.
System Settings pages and devices: a glass plate with a glyph (scripts/placas.py), full bleed below 32 px. Emblems: a
round one. A name Breeze also has among actions or status is a symbol in menus and stays a line.

Writes into src/icons/flexoki-rams/: places-, mimetypes-, preferences- and devices- color/ and small/, emblems/ and
the matching sections of index.theme (kept idempotent). scripts/gerar-icones.py calls this after it rebuilds the theme, because it
removes the folder first. Glyphs come from the committed symbolic icons, plus a few Lucide (ISC) paths below
that the set lacks; the Lucide ones were typed from the upstream icons and checked on a contact sheet only.

Usage: scripts/gerar-icones-de-app.py
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True
from pastas_especiais import GLYPHS as FOLDER_GLYPHS, SPECIAL
from placas import DEVICES, EMBLEMS, GLYPHS as PLATE_GLYPHS, KEPT, SETTINGS
from tipos_de_arquivo import FAMILIES, GLYPHS

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEME = os.path.join(REPO, "src/icons/flexoki-rams")
PAPER, INK = "#FFFCF0", "#100F0F"
BREEZE = "/usr/share/icons/breeze"
CONTEXTS = ("actions", "categories", "devices", "places", "status")  # of the committed line set
STEPS = os.path.join(REPO, "scripts/dados/flexoki-estendido.json")
with open(STEPS) as steps:
    CORES = json.load(steps)["cores"]
# The base scale, which the extended palette leaves out.
BASE = {200: "#CECDC3", 500: "#878580", 700: "#575653", 800: "#403E3C"}
# Lucide glyphs the committed set lacks, 24 px grid, drawn with stroke-width 2 like upstream.
LUCIDE = {
    "terminal": '<path d="M12 19h8"/><path d="m4 17 6-6-6-6"/>',
    "download": '<path d="M12 15V3"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/>',
    "network": '<rect x="16" y="16" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="9" y="2" width="6" height="6" rx="1"/><path d="M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3"/><path d="M12 12V8"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "code": '<path d="m16 18 6-6-6-6"/><path d="m8 6-6 6 6 6"/>',
}
# Glyphs reused from the committed symbolic icons: name -> icon name (looked up in every context folder).
FROM_SET = {
    "music": "applications-multimedia", "camera": "camera-photo", "book": "applications-office",
    "film": "video-mp4", "home": "user-home", "monitor": "computer", "folder": "folder",
    "trash": "user-trash",
}
# KIconLoader shortens a missing name to its prefix inside one theme, so an icon named N also answers N-anything that
# Breeze has and we lack. install.sh links those neighbours beside ours (keep_neighbours).
# Folders: icon name -> glyph on the front.
FOLDERS = {
    "folder-documents": "book", "folder-download": "download", "folder-music": "music",
    "folder-pictures": "camera", "folder-videos": "film", "user-desktop": "monitor",
    "folder": None, "user-home": "home", "user-trash": "trash", "user-trash-full": "trash", "folder-network": "network",
    "network-workgroup": "network", "folder-remote": "globe", "folder-recent": "clock", "folder-open-recent": "clock",
    "inode-directory": None,  # what Dolphin asks for; Breeze's alias would win without it
}

# Line twins for the -symbolic names Breeze has, so they never fall to a tile or a colored folder: name -> glyph.
SYMBOLIC_TWINS = {
    "utilities-terminal-symbolic": "terminal", "kate-symbolic": "code", "system-file-manager-symbolic": "folder",
    "folder-documents-symbolic": "folder", "folder-download-symbolic": "folder", "folder-music-symbolic": "folder",
    "folder-pictures-symbolic": "folder", "folder-videos-symbolic": "folder", "inode-directory-symbolic": "folder",
    "folder-network-symbolic": "network", "network-workgroup-symbolic": "network", "folder-remote-symbolic": "globe",
    "folder-recent-symbolic": "clock", "folder-open-recent-symbolic": "clock",
}


def set_glyph(file):
    """Inner elements of a committed symbolic icon: the 24 px Lucide drawing, without its group."""
    found = [p for c in ("actions", "categories", "devices", "places", "status")
             if os.path.exists(p := os.path.join(THEME, c, "scalable", f"{file}-symbolic.svg"))]
    assert found, f"no symbolic icon named {file}: run gerar-icones.py with --lucide, which adds the everyday icons"
    text = open(found[0]).read()
    m = re.search(r'<g transform="scale\(\.916666667\)"[^>]*>(.*)</g></g>', text, re.S)
    assert m, f"unexpected glyph format in {file}"
    return m.group(1).strip()


def glyph(name):
    if name in LUCIDE:
        return LUCIDE[name]
    if name in FROM_SET:
        return set_glyph(FROM_SET[name])
    return FOLDER_GLYPHS.get(name) or GLYPHS[name]


def gradient(name, *stops):
    """Top to bottom; each stop is (offset, color, opacity)."""
    return (f'<linearGradient id="{name}" x1="0" y1="0" x2="0" y2="1">'
            + "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops) + '</linearGradient>')


def box(x, y, w, h, r, paint):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" {paint}/>'


def stroke_group(name, scale, x, y, color, width=2):
    return (f'<g transform="translate({x} {y}) scale({scale})" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round">{glyph(name).replace("currentColor", color)}</g>')


def tones(hue):
    """The steps of one hue, and the two the glass front runs between: the lighter one holds a paper glyph at 3:1."""
    if hue == "base":
        return BASE, BASE[500], BASE[700]
    if hue == "black":
        return {200: BASE[500], 500: BASE[500], 800: INK}, BASE[700], BASE[800]
    if hue == "brown":
        return tones("orange")[0], "#" + CORES["orange-700"], "#" + CORES["orange-850"]
    c = {n: "#" + CORES[f"{hue}-{n}"] for n in (200, 400, 500, 600, 700, 800)}
    top, bottom = {"blue": (400, 600), "yellow": (700, 800)}.get(hue, (500, 700))
    return c, c[top], c[bottom]


def list_color(hue):
    """The line of a colored folder below 32 px: black and brown take their own step, or they would match gray and
    orange. Both still show on the dark and on the light background."""
    return {"black": "#6F6E69", "brown": "#" + CORES["orange-700"]}.get(hue) or tones(hue)[0][500]


def folder(name, hue="blue"):
    """A dark back plate, a paper sheet and a glass front, like the application icons. Gradients only: Qt draws no blur."""
    c, top, bottom = tones(hue)
    opacity = .94 if hue == "blue" else .95  # cyan and gray need the extra point to hold 3:1
    defs = (gradient("front", (0, top, opacity), (1, bottom, .98)) + gradient("sheen", (0, PAPER, .06), (1, PAPER, 0))
            + gradient("back", (0, c[500], 1), (1, c[800], 1)) + gradient("sheet", (0, PAPER, 1), (1, "#DAD8CE", 1))
            + gradient("rim", (0, PAPER, .55), (.35, PAPER, .12), (1, PAPER, .22)) + gradient("cast", (0, INK, 0), (1, INK, .32))
            + f'<radialGradient id="ground"><stop offset="0" stop-color="{INK}" stop-opacity=".34"/><stop offset=".7" stop-color="{INK}" '
              f'stop-opacity=".16"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>')
    body = ('<ellipse cx="32" cy="54.6" rx="29" ry="4.2" fill="url(#ground)"/>'
            '<path d="M7 15.5a5 5 0 0 1 5-5h10.6a5 5 0 0 1 3.6 1.5l2.6 2.7a3 3 0 0 0 2.1.8H52a5 5 0 0 1 5 5V48a5 5 0 0 1-5 5H12a5 5 0 0 1-5-5z" fill="url(#back)"/>'
            f'<path d="M7.6 16a4.6 4.6 0 0 1 4.6-4.9h10.2a4.6 4.6 0 0 1 3.4 1.4" fill="none" stroke="{c[200]}" stroke-opacity=".6" stroke-width=".9" stroke-linecap="round"/>'
            + box(12, 18.5, 40, 24, 2.6, 'fill="url(#sheet)"') + box(7, 20.5, 50, 4.5, 0, 'fill="url(#cast)"')
            + box(4, 25, 56, 29.5, 5.5, 'fill="url(#front)"') + box(4, 25, 56, 13, 5.5, 'fill="url(#sheen)"')
            + box(4.45, 25.45, 55.1, 28.6, 5.05, 'fill="none" stroke="url(#rim)" stroke-width=".9"'))
    if name:  # centered on the front (4..60 by 25..54.5), over its own soft shadow
        body += f'<g opacity=".35">{stroke_group(name, .96, 20.48, 29.1, c[800], 2.3)}</g>' + stroke_group(name, .96, 20.48, 28.2, PAPER, 2.3)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>{defs}</defs>{body}</svg>\n'


def sheet(hue, inner):
    """A file: one sheet of colored glass with a folded corner. Gradients only, like folder()."""
    c, top, bottom = tones(hue)
    defs = (gradient("front", (0, top, .95), (1, bottom, .99)) + gradient("sheen", (0, PAPER, .06), (1, PAPER, 0))
            + f'<radialGradient id="ground"><stop offset="0" stop-color="{INK}" stop-opacity=".34"/><stop offset=".7" stop-color="{INK}" '
              f'stop-opacity=".16"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>')
    edge = f'fill="none" stroke="{PAPER}" stroke-opacity=".3" stroke-width=".9"'
    body = ('<ellipse cx="32" cy="57.6" rx="24" ry="3.8" fill="url(#ground)"/>'
            '<path d="M15 5h23l15 15v34a4 4 0 0 1-4 4H15a4 4 0 0 1-4-4V9a4 4 0 0 1 4-4z" fill="url(#front)"/>'
            + box(11, 20, 42, 14, 0, 'fill="url(#sheen)"')
            + f'<path d="M15 5.5h22.8L52.5 20.2" {edge}/><path d="M11.5 50V9A3.5 3.5 0 0 1 15 5.5" {edge}/>'
            f'<path d="M38 20h15v5z" fill="{INK}" opacity=".18"/><path d="M38 5l15 15H42a4 4 0 0 1-4-4z" fill="{c[200]}"/>')
    line = 'fill="none" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
    body += (f'<g transform="translate(18.8 27.3) scale(1.1)" stroke="{c[800]}" opacity=".35" {line}>{inner.replace("currentColor", c[800])}</g>'
             f'<g transform="translate(18.8 26.4) scale(1.1)" stroke="{PAPER}" {line}>{inner.replace("currentColor", PAPER)}</g>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>{defs}</defs>{body}</svg>\n'


def breeze_names(context):
    """Every icon name Breeze has in one context, with the file it shows for it (the 64 px one where sizes differ)."""
    names, root = {}, os.path.join(BREEZE, context)
    for size in sorted(os.listdir(root), key=lambda d: (d != "64", d != "32", d != "22", d)):
        for f in os.listdir(os.path.join(root, size)):
            if f.endswith(".svg"):
                names.setdefault(f[:-4], os.path.realpath(os.path.join(root, size, f)))
    return names


def stem(path):
    return os.path.basename(path)[:-4]


def drop_lines(name):
    """A line drawing of the same name would beat the glass from 16 to 64 px."""
    for context in CONTEXTS:
        if os.path.exists(line := os.path.join(THEME, context, "scalable", f"{name}.svg")):
            os.remove(line)


def folder_names():
    """Every folder name Breeze has in places, with its drawing: folder-*, and the aliases that lead to a folder."""
    return {name: d for name, path in breeze_names("places").items()
            if (d := stem(path)) and (name.startswith("folder") or d.startswith("folder") or d in FOLDERS)
            and not name.startswith("start-here")}  # the launcher: Breeze draws it as a folder below 32 px only


def own_line(name):
    """Whether the committed symbolic set already draws this name."""
    return any(os.path.exists(os.path.join(THEME, c, "scalable", f"{name}.svg")) for c in CONTEXTS)


def draw_special_folders(places, small, twins):
    """The rest of Breeze's folder names: the same glass folder, with a glyph or in another hue. Names that look the
    same link to one file; a -symbolic name is the plain folder line, like the twins above."""
    names = folder_names()
    if unknown := sorted({d for n, d in names.items() if not n.endswith("-symbolic") and d not in SPECIAL and d not in FOLDERS}):
        sys.exit(f"Breeze folder drawings not in scripts/pastas_especiais.py: {unknown}")
    drawn = {(g, "blue"): name for name, g in reversed(FOLDERS.items())}
    plain = "folder-documents-symbolic"  # any twin of the plain folder line
    for name, drawing in sorted(names.items()):
        if name in FOLDERS or name in SYMBOLIC_TWINS:
            continue
        if name.endswith("-symbolic"):
            if not own_line(name):
                os.symlink(f"{plain}.svg", os.path.join(twins, f"{name}.svg"))
            continue
        look = SPECIAL[drawing] if drawing in SPECIAL else (FOLDERS[drawing], "blue")
        if look in drawn:
            for d in (places, small):
                os.symlink(f"{drawn[look]}.svg", os.path.join(d, f"{name}.svg"))
        else:
            g, hue = look
            open(os.path.join(places, f"{name}.svg"), "w").write(folder(g, hue))
            line = symbolic_twin(g or "folder")
            if hue != "blue":  # a folder the user colored keeps its color in lists
                line = line.replace('class="ColorScheme-Text" ', "").replace('stroke="currentColor"', f'stroke="{list_color(hue)}"')
            open(os.path.join(small, f"{name}.svg"), "w").write(line)
            drawn[look] = name
        drop_lines(name)
    return len(names)


def file_types():
    """Every file type name Breeze has, with its drawing. inode-directory is a folder, drawn above."""
    return {name: stem(path) for name, path in breeze_names("mimetypes").items() if "/mimetypes/" in path}


def draw_file_types():
    """One drawing per family; every other name of the family links to it."""
    names = file_types()
    family = {drawing: key for key, (_, _, drawings) in FAMILIES.items() for drawing in drawings.split()}
    if unmapped := sorted(set(names.values()) - set(family)):
        sys.exit(f"Breeze drawings with no family in scripts/tipos_de_arquivo.py: {unmapped}")
    color, small = (os.path.join(THEME, f"mimetypes-{kind}/scalable") for kind in ("color", "small"))
    for d in (color, small):
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
    for key, (hue, g, drawings) in FAMILIES.items():
        first = drawings.split()[0]
        for d, svg in ((color, sheet(hue, GLYPHS[g])), (small, line_icon(GLYPHS[g]))):
            open(os.path.join(d, f"{first}.svg"), "w").write(svg)
            for name, drawing in sorted(names.items()):
                if family[drawing] == key and name != first:
                    os.symlink(f"{first}.svg", os.path.join(d, f"{name}.svg"))
    for name in names:  # a line drawing of the same name would beat the sheet from 16 to 64 px
        drop_lines(name)
    return len(names)


def ground(cy, rx):
    return (f'<ellipse cx="32" cy="{cy}" rx="{rx}" ry="4" fill="url(#ground)"/>',
            f'<radialGradient id="ground"><stop offset="0" stop-color="{INK}" stop-opacity=".34"/><stop offset=".7" stop-color="{INK}" '
            f'stop-opacity=".16"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>')


def glyph_at(inner, x, y, scale, color, width, opacity=1):
    return (f'<g transform="translate({x} {y}) scale({scale})" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round" opacity="{opacity}">{inner.replace("currentColor", color)}</g>')


def plate(g, hue):
    """A settings page or a device: a glass plate with a paper glyph. Returns the drawing from 32 px up and the one below,
    which has no margin or shadow to spare pixels on."""
    c, top, bottom = tones(hue)
    front = gradient("front", (0, top, .96), (1, bottom, .99))
    shadow, defs = ground(57.5, 26)
    full = (front + gradient("sheen", (0, PAPER, .06), (1, PAPER, 0)) + gradient("rim", (0, PAPER, .55), (.35, PAPER, .12), (1, PAPER, .22)) + defs,
            shadow + box(6, 5, 52, 52, 13, 'fill="url(#front)"') + box(6, 5, 52, 24, 13, 'fill="url(#sheen)"')
            + box(6.45, 5.45, 51.1, 51.1, 12.55, 'fill="none" stroke="url(#rim)" stroke-width=".9"')
            + glyph_at(PLATE_GLYPHS[g], 17.6, 17.6, 1.2, c[800], 2.2, .35) + glyph_at(PLATE_GLYPHS[g], 17.6, 16.6, 1.2, PAPER, 2.2))
    small = front, box(2, 2, 60, 60, 15, 'fill="url(#front)"') + glyph_at(PLATE_GLYPHS[g], 11, 11, 1.75, PAPER, 2.4)
    return [canvas(*full), canvas(*small)]


def emblem(g, hue):
    """A badge over another icon: a round plate with a paper rim, so it stands off a folder of its own color."""
    if g.startswith("rating"):
        return [star(g)]
    _, top, bottom = tones(hue)
    return [canvas(gradient("front", (0, top, 1), (1, bottom, 1)),
                   '<circle cx="32" cy="32" r="30" fill="url(#front)"/>'
                   f'<circle cx="32" cy="32" r="29" fill="none" stroke="{PAPER}" stroke-opacity=".6" stroke-width="3"/>'
                   + glyph_at(PLATE_GLYPHS[g], 14, 14, 1.5, PAPER, 2.8))]


def star(kind):
    """The rating stars: full, half and empty, not badges."""
    gold = tones("yellow")[0][500]
    shape = "M32 5l8.2 17.2 18.8 2.4-13.8 13 3.6 18.6L32 47l-16.8 9.2 3.6-18.6L5 24.6l18.8-2.4z"
    fill = {"rating": f'<path d="{shape}" fill="{gold}"/>', "rating-half": f'<path d="M32 5v42l-16.8 9.2 3.6-18.6L5 24.6l18.8-2.4z" fill="{gold}"/>',
            "rating-unrated": ""}[kind]
    return canvas("", fill + f'<path id="star" d="{shape}" fill="none" stroke="{gold}" stroke-width="4" stroke-linejoin="round"/>')


def canvas(defs, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>{defs}</defs>{body}</svg>\n'


def write_looks(looks, folders, draw):
    """`looks` is name: what it looks like. One file per look in each folder, the other names link to it."""
    paths = [os.path.join(THEME, d, "scalable") for d in folders]
    for d in paths:
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
    drawn = {}
    for name, look in sorted(looks.items()):
        if look not in drawn:
            drawn[look] = name
            for d, svg in zip(paths, draw(*look)):
                open(os.path.join(d, f"{name}.svg"), "w").write(svg)
        else:
            for d in paths:
                os.symlink(f"{drawn[look]}.svg", os.path.join(d, f"{name}.svg"))
        drop_lines(name)


def draw_plates():
    """System Settings pages, devices and emblems. Symbolic names, and names that are also actions or status, stay lines."""
    symbols = set(breeze_names("actions")) | set(breeze_names("status"))
    ours = {f[:-4] for d in ("apps/64", "places-color/scalable", "mimetypes-color/scalable") for f in os.listdir(os.path.join(THEME, d))}

    def plain(context):
        return {name: stem(path) for name, path in breeze_names(context).items()
                if not name.endswith(("-symbolic", "-rtl")) and name not in symbols | ours}

    pages = plain("preferences")
    looks_like = {pages[name]: look for name, look in SETTINGS.items() if name in pages}
    settings = {name: looks_like[d] for name, d in pages.items() if d in looks_like} | SETTINGS
    settings = {name: look for name, look in settings.items() if name not in ours | symbols}

    devices, emblems = plain("devices"), plain("emblems")
    if unknown := sorted(set(devices.values()) - set(DEVICES) - KEPT) + sorted(
            d for d in set(emblems.values()) - set(EMBLEMS) if not d.startswith("rating")):
        sys.exit(f"Breeze drawings not in scripts/placas.py: {unknown}")
    devices = {name: (DEVICES[d], "base") for name, d in devices.items() if d in DEVICES and name not in settings}
    emblems = {name: EMBLEMS.get(d, (d, "yellow")) for name, d in emblems.items()}

    write_looks(settings, ("preferences-color", "preferences-small"), plate)
    write_looks(devices, ("devices-color", "devices-small"), plate)
    write_looks(emblems, ("emblems",), emblem)
    return len(settings), len(devices), len(emblems)


def start_marks():
    """The launcher's own marks: solid shapes, where the Plasma logo's loose dots looked cut off at the screen's corner.
    The squares are the layout's; the disc is there for whoever picks it in the launcher's settings."""
    squares = "".join(f'<rect x="{x}" y="{y}" width="7.5" height="7.5" rx="2"/>' for x in (2.5, 12) for y in (2.5, 12))
    for name, shapes in (("start-here-flexoki-rams", squares), ("start-here-flexoki-rams-circle", '<circle cx="11" cy="11" r="8"/>')):
        with open(os.path.join(THEME, "actions/scalable", f"{name}-symbolic.svg"), "w") as svg:
            svg.write('<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 22 22"><defs><style id="current-color-scheme">'
                      '.ColorScheme-Text{color:#CECDC3;}</style></defs><g class="ColorScheme-Text" fill="currentColor">'
                      f'{shapes}</g></svg>\n')


def symbolic_twin(name):
    return line_icon(glyph(name))


def line_icon(inner):
    """A 22 px line icon in the committed set's own wrapper (currentColor), so it follows the color scheme."""
    template = open(os.path.join(THEME, "places/scalable/folder-symbolic.svg")).read()
    svg, found = re.subn(r'(<g transform="scale\(\.916666667\)"[^>]*>).*(</g></g>)', lambda m: m.group(1) + inner + m.group(2),
                         template, flags=re.S)
    assert found == 1, "unexpected format in places/scalable/folder-symbolic.svg"
    return svg


def patch_index():
    path = os.path.join(THEME, "index.theme")
    text = open(path).read()
    text = re.sub(r"\n\[apps/\d+\]\n(?:[^\[\n].*\n?)*", "\n", re.sub(r",apps/\d+(?=,|$)", "", text, flags=re.M))
    sizes = sorted(int(d) for d in os.listdir(os.path.join(THEME, "apps")) if d.isdigit())
    color = (64, 32, 512)
    small = (22, 16, 31)
    dirs = {"places-color/scalable": ("Places", color), "places-small/scalable": ("Places", small),
            "mimetypes-color/scalable": ("MimeTypes", color), "mimetypes-small/scalable": ("MimeTypes", small),
            "preferences-color/scalable": ("Applications", color), "preferences-small/scalable": ("Applications", small),
            "devices-color/scalable": ("Devices", color), "devices-small/scalable": ("Devices", small),
            "emblems/scalable": ("Emblems", (16, 8, 256)), "apps-symbolic/scalable": ("Applications", (22, 16, 64))}
    for d in dirs:  # drop an earlier copy first, so a changed size takes effect
        text = re.sub(rf"\n\[{re.escape(d)}\]\n(?:[^\[\n].*\n?)*", "\n", text)
        text = re.sub(rf",{re.escape(d)}(?=,|$)", "", text, flags=re.M)
    for d, (ctx, (size, low, high)) in dirs.items():
        text = re.sub(r"^(Directories=.*)$", lambda m: m.group(1) + "," + d, text, count=1, flags=re.M)
        text = text.rstrip("\n") + f"\n\n[{d}]\nSize={size}\nMinSize={low}\nMaxSize={high}\nContext={ctx}\nType=Scalable\n"
    text = re.sub(r"^(Directories=.*)$", lambda m: m.group(1) + "".join(f",apps/{n}" for n in sizes), text, count=1, flags=re.M)
    text += "".join(f"\n[apps/{n}]\nSize={n}\nType=Fixed\nContext=Applications\n" for n in sizes)
    text = re.sub(r"\n{3,}", "\n\n", text)
    open(path, "w").write(text)


def main():
    places = os.path.join(THEME, "places-color/scalable")
    small = os.path.join(THEME, "places-small/scalable")
    twins = os.path.join(THEME, "apps-symbolic/scalable")
    for d in (places, small, twins):
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
    for name, g in FOLDERS.items():
        open(os.path.join(places, f"{name}.svg"), "w").write(folder(g))
        open(os.path.join(small, f"{name}.svg"), "w").write(symbolic_twin(g or "folder"))
        for context in ("actions", "places"):  # gerar-icones.py draws some for every size up to 64 px: they would beat the folder
            if os.path.exists(line := os.path.join(THEME, context, "scalable", f"{name}.svg")):
                os.remove(line)
    for name, g in SYMBOLIC_TWINS.items():
        open(os.path.join(twins, f"{name}.svg"), "w").write(symbolic_twin(g))
    folders = draw_special_folders(places, small, twins)
    types = draw_file_types()
    settings, devices, emblems = draw_plates()
    start_marks()
    patch_index()
    print(f"wrote {folders} folder names, {types} file type names in {len(FAMILIES)} families, {settings} settings, {devices} device and {emblems} emblem names and {len(SYMBOLIC_TWINS)} symbolic twins")


if __name__ == "__main__":
    main()
