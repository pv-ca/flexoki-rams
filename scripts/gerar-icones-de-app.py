#!/usr/bin/env python3
"""Draw the Flexoki-Rams application tiles and folders (the "Eden geometry" of DESIGN.md Q5).

Application tiles: a rounded square on a 64 px grid, a vertical gradient from the Flexoki 400 to the 600
tone of one hue, and one Lucide glyph in paper white. Folders: a flat Flexoki blue folder with the glyph of
its kind from 32 px up, the glyph alone as a line icon below that (sidebars). Brand apps (Firefox and the like) keep their own icons.

Writes into src/icons/flexoki-rams/: apps/scalable/, places-color/scalable/, places-small/scalable/ and the matching sections of
index.theme (kept idempotent). scripts/gerar-icones.py calls this after it rebuilds the theme, because it
removes the folder first. Glyphs come from the committed symbolic icons, plus a few Lucide (ISC) paths below
that the set lacks; the Lucide ones were typed from the upstream icons and checked on a contact sheet only.

Usage: scripts/gerar-icones-de-app.py
"""
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEME = os.path.join(REPO, "src/icons/flexoki-rams")
PAPER = "#FFFCF0"
# Flexoki 400 / 600 tones (https://stephango.com/flexoki) and a neutral pair.
HUES = {
    "red": ("#D14D41", "#AF3029"), "orange": ("#DA702C", "#BC5215"),
    # Yellow and cyan 400 give the white glyph under 3:1, so these start at the 600 tone and end 18% darker.
    "yellow": ("#AD8301", "#8E6B01"),
    "green": ("#879A39", "#66800B"), "cyan": ("#24837B", "#1E6C66"), "blue": ("#4385BE", "#205EA6"),
    "purple": ("#8B7EC8", "#5E409D"), "magenta": ("#CE5D97", "#A02F6F"), "gray": ("#878580", "#575653"),
    "ink": ("#403E3C", "#1C1B1A"),
}
# Lucide glyphs the committed set lacks, 24 px grid, drawn with stroke-width 2 like upstream.
LUCIDE = {
    "terminal": '<path d="M12 19h8"/><path d="m4 17 6-6-6-6"/>',
    "mail": '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    "file-text": ('<path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12'
                  'a2 2 0 0 1-2 2z"/><path d="M14 2v5a1 1 0 0 0 1 1h5"/><path d="M10 9H8"/><path d="M16 13H8"/>'
                  '<path d="M16 17H8"/>'),
    "shopping-bag": ('<path d="M16 10a4 4 0 0 1-8 0"/><path d="M3.103 6.034h17.794"/><path d="M3.4 5.467a2 2 0 0 0-.4 '
                     '1.2V20a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6.667a2 2 0 0 0-.4-1.2l-2-2.667A2 2 0 0 0 17 2H7a2 2 0 0 0-1.6.8z"/>'),
    "download": '<path d="M12 15V3"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/>',
    "activity": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    "calculator": ('<rect width="16" height="20" x="4" y="2" rx="2"/><path d="M8 6h8"/><path d="M16 14v4"/><path d="M16 10h.01"/>'
                   '<path d="M12 10h.01"/><path d="M8 10h.01"/><path d="M12 14h.01"/><path d="M8 14h.01"/><path d="M12 18h.01"/>'
                   '<path d="M8 18h.01"/>'),
    "network": '<rect x="16" y="16" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="9" y="2" width="6" height="6" rx="1"/><path d="M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3"/><path d="M12 12V8"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "code": '<path d="m16 18 6-6-6-6"/><path d="m8 6-6 6 6 6"/>',
}
# Glyphs reused from the committed symbolic icons: name -> icon name (looked up in every context folder).
FROM_SET = {
    "cog": "configure", "music": "applications-multimedia", "camera": "camera-photo", "book": "applications-office",
    "film": "video-mp4", "home": "user-home", "monitor": "computer", "folder": "folder",
    "trash": "user-trash",
}
# App tiles: icon names (what the .desktop files ask for) -> (hue, glyph). KIconLoader shortens a missing name to its
# prefix inside one theme, so a tile named N also answers N-anything that Breeze has and we lack. install.sh links those
# neighbours beside ours (keep_neighbours); the -symbolic names of the tiles below get a line twin (SYMBOLIC_TWINS).
APPS = {
    "org.kde.dolphin": ("blue", "folder"), "org.kde.kate": ("green", "code"), "gwenview": ("magenta", "camera"),
    "okular": ("yellow", "book"), "utilities-system-monitor": ("cyan", "activity"),
    "accessories-calculator": ("orange", "calculator"),
    "preferences-system": ("gray", "cog"),
    "plasmadiscover": ("cyan", "shopping-bag"), "system-file-manager": ("blue", "folder"),
    "utilities-terminal": ("ink", "terminal"), "konsole": ("ink", "terminal"),
    "kwrite": ("orange", "file-text"), "kate": ("green", "code"),
    "org.kde.spectacle": ("red", "camera"), "spectacle": ("red", "camera"),
}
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
    return LUCIDE[name] if name in LUCIDE else set_glyph(FROM_SET[name])


def gradient(i, top, bottom):
    return (f'<linearGradient id="g{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/>'
            f'<stop offset="1" stop-color="{bottom}"/></linearGradient>')


def stroke_group(name, scale, x, y, color, width=2):
    return (f'<g transform="translate({x} {y}) scale({scale})" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round">{glyph(name)}</g>')


def tile(hue, name):
    top, bottom = HUES[hue]
    # Tile 56 px on a 64 px grid, corner 13 px (the 22% of Apple's icon grid). Glyph 36 px, centered.
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>'
            + gradient(0, top, bottom) + '</defs><rect x="4" y="4" width="56" height="56" rx="13" fill="url(#g0)"/>'
            + '<rect x="4.5" y="4.5" width="55" height="55" rx="12.5" fill="none" stroke="#FFFCF0" stroke-opacity=".18"/>'
            + stroke_group(name, 1.5, 14, 14, PAPER) + '</svg>\n')


def folder(name):
    top, bottom = HUES["blue"]
    # Back plate with its tab, then the front panel; the front is lighter so the glyph reads on it.
    body = ('<path d="M6 14a4 4 0 0 1 4-4h12.5a4 4 0 0 1 3.2 1.6L28 14.5h26a4 4 0 0 1 4 4V50a4 4 0 0 1-4 4H10a4 4 0 0 1-4-4z" '
            f'fill="{bottom}"/><rect x="6" y="20" width="52" height="34" rx="4" fill="url(#g0)"/>')
    if name:
        body += stroke_group(name, 1.1, 18.8, 23.8, PAPER, 2.2)  # centered on the front panel (6..58 by 20..54)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>'
            + gradient(0, top, bottom) + '</defs>' + body + '</svg>\n')


def symbolic_twin(name):
    """A 22 px line icon in the committed set's own wrapper (currentColor), so it follows the color scheme."""
    template = open(os.path.join(THEME, "places/scalable/folder-symbolic.svg")).read()
    inner = glyph(name)
    return re.sub(r'(<g transform="scale\(\.916666667\)"[^>]*>).*(</g></g>)', lambda m: m.group(1) + inner + m.group(2),
                  template, flags=re.S)


def patch_index():
    path = os.path.join(THEME, "index.theme")
    text = open(path).read()
    dirs = ["apps/scalable", "places-color/scalable", "places-small/scalable", "apps-symbolic/scalable"]
    for d in dirs:  # drop an earlier copy first, so a changed size takes effect
        text = re.sub(rf"\n\[{re.escape(d)}\]\n(?:[^\[\n].*\n?)*", "\n", text)
        text = re.sub(rf",{re.escape(d)}(?=,|$)", "", text, flags=re.M)
    for d in dirs:
        ctx = "Places" if d.startswith("places") else "Applications"
        size, low, high = {"apps/scalable": (64, 16, 512), "places-color/scalable": (64, 32, 512),
                           "places-small/scalable": (22, 16, 31), "apps-symbolic/scalable": (22, 16, 64)}[d]
        text = re.sub(r"^(Directories=.*)$", lambda m: m.group(1) + "," + d, text, count=1, flags=re.M)
        text = text.rstrip("\n") + f"\n\n[{d}]\nSize={size}\nMinSize={low}\nMaxSize={high}\nContext={ctx}\nType=Scalable\n"
    open(path, "w").write(text)


def main():
    apps = os.path.join(THEME, "apps/scalable")
    places = os.path.join(THEME, "places-color/scalable")
    small = os.path.join(THEME, "places-small/scalable")
    twins = os.path.join(THEME, "apps-symbolic/scalable")
    for d in (apps, places, small, twins):
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
    for name, (hue, g) in APPS.items():
        open(os.path.join(apps, f"{name}.svg"), "w").write(tile(hue, g))
    for name, g in FOLDERS.items():
        open(os.path.join(places, f"{name}.svg"), "w").write(folder(g))
        open(os.path.join(small, f"{name}.svg"), "w").write(symbolic_twin(g or "folder"))
        for context in ("actions", "places"):  # gerar-icones.py draws some for every size up to 64 px: they would beat the folder
            if os.path.exists(line := os.path.join(THEME, context, "scalable", f"{name}.svg")):
                os.remove(line)
    for name, g in SYMBOLIC_TWINS.items():
        open(os.path.join(twins, f"{name}.svg"), "w").write(symbolic_twin(g))
    patch_index()
    print(f"wrote {len(APPS)} app tiles, {len(FOLDERS)} folders and {len(SYMBOLIC_TWINS)} symbolic twins")


if __name__ == "__main__":
    main()
