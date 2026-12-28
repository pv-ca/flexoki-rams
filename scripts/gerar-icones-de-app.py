#!/usr/bin/env python3
"""Draw the Flexoki-Rams folders and the line twins (the "Eden geometry" of DESIGN.md Q5).

The KDE applications have finished pictures in apps/SIZE (src/icons/README.md), which this script only lists in
index.theme. Folders: a Flexoki blue glass folder with the glyph of
its kind from 32 px up, the glyph alone as a line icon below that (sidebars). Brand apps (Firefox and the like) keep their own icons.

Writes into src/icons/flexoki-rams/: places-color/scalable/, places-small/scalable/ and the matching sections of
index.theme (kept idempotent). scripts/gerar-icones.py calls this after it rebuilds the theme, because it
removes the folder first. Glyphs come from the committed symbolic icons, plus a few Lucide (ISC) paths below
that the set lacks; the Lucide ones were typed from the upstream icons and checked on a contact sheet only.

Usage: scripts/gerar-icones-de-app.py
"""
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEME = os.path.join(REPO, "src/icons/flexoki-rams")
PAPER, INK = "#FFFCF0", "#100F0F"
# Flexoki blues (https://stephango.com/flexoki).
BLUE = {200: "#92BFDB", 400: "#4385BE", 500: "#3171B2", 600: "#205EA6", 800: "#163B66"}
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
    return LUCIDE[name] if name in LUCIDE else set_glyph(FROM_SET[name])


def gradient(name, *stops):
    """Top to bottom; each stop is (offset, color, opacity)."""
    return (f'<linearGradient id="{name}" x1="0" y1="0" x2="0" y2="1">'
            + "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops) + '</linearGradient>')


def box(x, y, w, h, r, paint):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" {paint}/>'


def stroke_group(name, scale, x, y, color, width=2):
    return (f'<g transform="translate({x} {y}) scale({scale})" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round">{glyph(name)}</g>')


def folder(name):
    """A dark back plate, a paper sheet and a blue glass front, like the application icons. Gradients only: Qt draws no blur."""
    defs = (gradient("front", (0, BLUE[400], .94), (1, BLUE[600], .98)) + gradient("sheen", (0, PAPER, .06), (1, PAPER, 0))
            + gradient("back", (0, BLUE[500], 1), (1, BLUE[800], 1)) + gradient("sheet", (0, PAPER, 1), (1, "#DAD8CE", 1))
            + gradient("rim", (0, PAPER, .55), (.35, PAPER, .12), (1, PAPER, .22)) + gradient("cast", (0, INK, 0), (1, INK, .32))
            + f'<radialGradient id="ground"><stop offset="0" stop-color="{INK}" stop-opacity=".34"/><stop offset=".7" stop-color="{INK}" '
              f'stop-opacity=".16"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>')
    body = ('<ellipse cx="32" cy="54.6" rx="29" ry="4.2" fill="url(#ground)"/>'
            '<path d="M7 15.5a5 5 0 0 1 5-5h10.6a5 5 0 0 1 3.6 1.5l2.6 2.7a3 3 0 0 0 2.1.8H52a5 5 0 0 1 5 5V48a5 5 0 0 1-5 5H12a5 5 0 0 1-5-5z" fill="url(#back)"/>'
            f'<path d="M7.6 16a4.6 4.6 0 0 1 4.6-4.9h10.2a4.6 4.6 0 0 1 3.4 1.4" fill="none" stroke="{BLUE[200]}" stroke-opacity=".6" stroke-width=".9" stroke-linecap="round"/>'
            + box(12, 18.5, 40, 24, 2.6, 'fill="url(#sheet)"') + box(7, 20.5, 50, 4.5, 0, 'fill="url(#cast)"')
            + box(4, 25, 56, 29.5, 5.5, 'fill="url(#front)"') + box(4, 25, 56, 13, 5.5, 'fill="url(#sheen)"')
            + box(4.45, 25.45, 55.1, 28.6, 5.05, 'fill="none" stroke="url(#rim)" stroke-width=".9"'))
    if name:  # centered on the front (4..60 by 25..54.5), over its own soft shadow
        body += f'<g opacity=".35">{stroke_group(name, .96, 20.48, 29.1, BLUE[800], 2.3)}</g>' + stroke_group(name, .96, 20.48, 28.2, PAPER, 2.3)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>{defs}</defs>{body}</svg>\n'


def symbolic_twin(name):
    """A 22 px line icon in the committed set's own wrapper (currentColor), so it follows the color scheme."""
    template = open(os.path.join(THEME, "places/scalable/folder-symbolic.svg")).read()
    inner = glyph(name)
    return re.sub(r'(<g transform="scale\(\.916666667\)"[^>]*>).*(</g></g>)', lambda m: m.group(1) + inner + m.group(2),
                  template, flags=re.S)


def patch_index():
    path = os.path.join(THEME, "index.theme")
    text = open(path).read()
    text = re.sub(r"\n\[apps/\d+\]\n(?:[^\[\n].*\n?)*", "\n", re.sub(r",apps/\d+(?=,|$)", "", text, flags=re.M))
    sizes = sorted(int(d) for d in os.listdir(os.path.join(THEME, "apps")) if d.isdigit())
    dirs = ["places-color/scalable", "places-small/scalable", "apps-symbolic/scalable"]
    for d in dirs:  # drop an earlier copy first, so a changed size takes effect
        text = re.sub(rf"\n\[{re.escape(d)}\]\n(?:[^\[\n].*\n?)*", "\n", text)
        text = re.sub(rf",{re.escape(d)}(?=,|$)", "", text, flags=re.M)
    for d in dirs:
        ctx = "Places" if d.startswith("places") else "Applications"
        size, low, high = {"places-color/scalable": (64, 32, 512), "places-small/scalable": (22, 16, 31), "apps-symbolic/scalable": (22, 16, 64)}[d]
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
    # File types the source draws as lines at every size: Dolphin showed them among Breeze's colored sheets. The
    # -symbolic twins stay, for the folders above and for menus.
    for name in ("application-octet-stream", "audio-mpeg", "video-mp4"):
        if os.path.exists(line := os.path.join(THEME, "actions/scalable", f"{name}.svg")):
            os.remove(line)
    for name, g in SYMBOLIC_TWINS.items():
        open(os.path.join(twins, f"{name}.svg"), "w").write(symbolic_twin(g))
    patch_index()
    print(f"wrote {len(FOLDERS)} folders and {len(SYMBOLIC_TWINS)} symbolic twins")


if __name__ == "__main__":
    main()
