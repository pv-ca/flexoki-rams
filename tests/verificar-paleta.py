#!/usr/bin/env python3
"""Check that every color in the theme sources belongs to the Flexoki palette.

The palette is the extended Flexoki (scripts/dados/flexoki-estendido.json), plus paper, black and the base scale.
Scanned: color schemes, Konsole schemes, GTK CSS, QML, SVG and SVGZ (gzip), Plasma Style and SDDM files under src/.
Not scanned: src/breeze-modificado (upstream C++ fork, colors come from the active color scheme), src/cursores,
binary images, and the application tiles and blue folders (src/icons/flexoki-rams/apps, apps-symbolic and
places-color), which are being redrawn.

Forms read: #rgb, #rrggbb, #rrggbbaa / #aarrggbb (kept whole, so an alpha form is never in the palette: write the
opacity apart), rgb(r,g,b) (rgba(...) always fails, like the alpha hex forms), and `Name=r,g,b` lines in .colors and .colorscheme files. Fragment ids such as
url(#abc123) or href="#decade" are not colors.

A color outside the palette fails unless tests/paleta-excecoes.txt lists it for that file. One line per exception:
    <glob relative to the repository>\t<HEX without #>\t<reason>
`*` stays inside one folder, `**` crosses folders. Prints each violation as file, color and count; exits 1 on any
violation, unreadable file or malformed exception line.

Usage: tests/verificar-paleta.py
"""
import gzip
import json
import re
import sys
import zlib
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCAN_SUFFIXES = {".colors", ".colorscheme", ".css", ".qml", ".svg", ".svgz", ".js", ".theme", ".conf", ".desktop"}
SKIP_PREFIXES = ("src/breeze-modificado/", "src/cursores/", "src/fundos/", "src/icons/flexoki-rams/apps/",
                 "src/icons/flexoki-rams/apps-symbolic/", "src/icons/flexoki-rams/places-color/")
# Base scale: github.com/kepano/flexoki README (the same list scripts/analisar-cores.py uses).
BASE = ("F2F0E5 E6E4D9 DAD8CE CECDC3 B7B5AC 9F9D96 878580 6F6E69 575653 403E3C 343331 282726 1C1B1A").split()

# Placeholder colors the Plasma SVG engine replaces at run time with the active color scheme: never drawn as written.
SCHEME_STYLE = re.compile(r'<style[^>]*id="current-color-scheme"[^>]*>.*?</style>', re.S)
# Inkscape's page and guide colors (pagecolor, bordercolor): editor metadata, never drawn.
EDITOR_META = re.compile(r"<[^<>]*namedview[^<>]*>")
ID_REF = re.compile(r"""url\(\s*#[^)]*\)|href\s*=\s*["']#[^"']*["']""")
HEX = re.compile(r"#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-fA-F_-])")
RGB = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(,[^)]*)?\)")
TRIPLE = re.compile(r"^[A-Za-z_]+=(\d+),(\d+),(\d+)\s*$", re.M)
TRIPLE_SUFFIXES = {".colors", ".colorscheme"}  # elsewhere `Size=22,22,22` is not a color


def palette():
    cores = json.loads((REPO / "scripts/dados/flexoki-estendido.json").read_text())["cores"]
    return {v.upper() for v in cores.values()} | {"FFFCF0", "100F0F"} | set(BASE)


def glob_regex(glob):
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3  # zero or more folders
        elif glob.startswith("**", i):
            out, i = out + ".*", i + 2
        elif glob[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif glob[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(glob[i]), i + 1
    return re.compile(out + r"\Z")


def exceptions():
    path = REPO / "tests/paleta-excecoes.txt"
    out = []
    if path.exists():
        for n, line in enumerate(path.read_text().splitlines(), 1):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = s.split("\t")
            if len(parts) < 3 or not parts[2].strip():
                raise ValueError(f"{path.name}:{n}: expected <glob><TAB><HEX><TAB><reason>")
            out.append((glob_regex(parts[0].strip()), parts[1].strip().lstrip("#").upper()))
    return out


def colors_in(text, suffix=""):
    found = Counter()
    if suffix in (".svg", ".svgz"):
        text = EDITOR_META.sub("", SCHEME_STYLE.sub("", text))
    for h in HEX.findall(ID_REF.sub("", text)):
        found[(h[0] * 2 + h[1] * 2 + h[2] * 2 if len(h) == 3 else h).upper()] += 1
    triples = TRIPLE.findall(text) if suffix in TRIPLE_SUFFIXES else []
    for r, g, b, *alpha in [m + ("",) if len(m) == 3 else m for m in RGB.findall(text)] + triples:
        if max(int(r), int(g), int(b)) <= 255:
            found["%02X%02X%02X" % (int(r), int(g), int(b)) + ("A" if alpha and alpha[0] else "")] += 1
    return found


def selftest():
    assert colors_in('fill="#000" stop-color="#FFF"') == {"000000": 1, "FFFFFF": 1}
    assert colors_in('c="#80ffffff"') == {"80FFFFFF": 1}
    assert colors_in('fill="url(#abc123)" href="#decade" id="#dead00-grad"') == {}
    assert colors_in("Size=22,22,22\nVersion=1,2,3\n", ".conf") == {}
    assert colors_in("Color=16,15,15\n", ".colors") == {"100F0F": 1}
    assert colors_in("rgb(300,0,0) rgb(1, 2, 3)") == {"010203": 1}
    assert colors_in("rgba(16, 15, 15, 0.8)") == {"100F0FA": 1}  # an alpha form is never in the palette
    assert colors_in('<style id="current-color-scheme">.A{color:#232629}</style><path fill="#da4453"/>', ".svg") == {"DA4453": 1}
    assert colors_in('<sodipodi:namedview pagecolor="#ffffff" bordercolor="#666666"/>', ".svg") == {}
    assert glob_regex("src/plasma/*.qml").match("src/plasma/Badge.qml")
    assert not glob_regex("src/plasma/*.qml").match("src/plasma/plasmoids/x/Badge.qml")
    assert glob_regex("src/**/*.qml").match("src/plasma/plasmoids/x/Badge.qml")
    assert glob_regex("src/plasma/**/foo.qml").match("src/plasma/foo.qml")
    assert glob_regex("src/plasma/**/foo.qml").match("src/plasma/a/b/foo.qml")
    assert not glob_regex("src/plasma/**/foo.qml").match("src/plasma/afoo.qml")


def main():
    selftest()
    try:
        pal, exc = palette(), exceptions()
    except ValueError as e:
        print(e)
        return 1
    bad, unreadable, scanned = [], [], 0
    for path in sorted((REPO / "src").rglob("*")):
        rel = path.relative_to(REPO).as_posix()
        if not path.is_file() or path.suffix not in SCAN_SUFFIXES or rel.startswith(SKIP_PREFIXES):
            continue
        try:
            raw = path.read_bytes()
            text = (gzip.decompress(raw) if path.suffix == ".svgz" else raw).decode("utf-8", "replace")
        except (OSError, EOFError, zlib.error) as e:
            unreadable.append(f"{rel}: cannot read ({type(e).__name__})")
            continue
        scanned += 1
        for hexa, n in sorted(colors_in(text, path.suffix).items()):
            if hexa not in pal and not any(g.match(rel) and hexa == e for g, e in exc):
                bad.append(f"{rel}: #{hexa} x{n} is not in the Flexoki palette")
    for line in unreadable + bad:
        print(line)
    print(f"{scanned} files scanned, {len(bad)} off-palette colors, {len(unreadable)} unreadable")
    return 1 if bad or unreadable else 0


if __name__ == "__main__":
    sys.exit(main())
