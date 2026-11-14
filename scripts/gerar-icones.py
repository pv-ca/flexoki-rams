#!/usr/bin/env python3
"""Generate Flexoki-Rams symbolic icons from Iconoir (regular, MIT): rounded single-line
glyphs close to Apple's SF Symbols, chosen on 2026-11-14 over Phosphor.

Writes two things from the same mapping, so the tray, panel and apps agree:
  1. the icon theme src/icons/flexoki-rams/ (status, devices, actions), inheriting Breeze
     for every name not mapped here;
  2. the Plasma Style's icons/*.svgz (audio, network, notification, preferences, system),
     which Plasma prefers over the icon theme in the tray. Elements not mapped keep Breeze's
     artwork, copied from the installed default style, so no tray icon goes missing.

Usage: scripts/gerar-icones.py <iconoir package/icons/regular dir>
(from `npm pack iconoir@7.12.2`; the generated files are committed, the source is not).
"""
import gzip
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BREEZE_ICONS = "/usr/share/icons/breeze"
BREEZE_STYLE_ICONS = "/usr/share/plasma/desktoptheme/default/icons"
THEME = os.path.join(REPO, "src/icons/flexoki-rams")
STYLE_ICONS = os.path.join(REPO, "src/plasma/desktoptheme/flexoki-rams/icons")

# (regex on the base name, Iconoir icon); first match wins.
RULES = [
    (r"audio-volume-muted", "sound-off"),
    (r"audio-volume-low", "sound-min"),
    (r"audio-volume-medium", "sound-low"),
    (r"audio-volume-high.*", "sound-high"),
    (r"microphone-sensitivity-muted", "microphone-mute"),
    (r"microphone-sensitivity-.*", "microphone"),
    (r"(network-bluetooth|preferences-system-bluetooth)-inactive", "bluetooth@dim"),
    (r"network-bluetooth|preferences-system-bluetooth|network-bluetooth-activated|preferences-system-bluetooth-activated", "bluetooth"),
    (r"network-wireless-(signal-none|0|connected-00)", "wifi@0"),
    (r"network-wireless-(signal-weak|20|connected-2[05])", "wifi@1"),
    (r"network-wireless-(signal-ok|40|60|connected-(40|50|60)|acquiring)", "wifi@2"),
    (r"network-wireless-(signal-(good|excellent)|80|100|connected-(75|80|100)|on|available)?", "wifi"),
    (r"network-wireless-(disconnected|off)", "wifi-off"),
    (r"network-(wired-(disconnected|unavailable)|offline|unavailable|disconnect)", "data-transfer-warning"),
    (r"network-(wired.*|connect)", "data-transfer-both"),
    (r"network-flightmode-on", "airplane"),
    (r"network-vpn", "shield-check"),
    (r"notifications?-disabled", "bell-off"),
    (r"notifications|notification-(active|empty|inactive)", "bell"),
    (r"battery-(caution|low|empty|missing).*", "battery-warning"),
    (r"battery-\d{3}-charging", "battery-charging"),
    (r"battery-0[0-1]0", "battery-empty"),
    (r"battery-0[2-3]0", "battery-25"),
    (r"battery-0[4-6]0", "battery-50"),
    (r"battery-0[7-9]0", "battery-75"),
    (r"battery-100", "battery-full"),
    (r"arrow-up|go-up", "nav-arrow-up"),
    (r"arrow-down|go-down", "nav-arrow-down"),
    (r"system-shutdown", "system-shut"),
    (r"system-search|edit-find", "search"),
    (r"configure", "settings"),
    (r"system-lock-screen", "lock"),
    (r"system-log-out", "log-out"),
    (r"system-reboot", "refresh"),
    (r"system-suspend", "half-moon"),
]
# Only these action names are replaced; the rest of Breeze's actions stay.
ACTIONS = {"arrow-up", "arrow-down", "go-up", "go-down", "system-shutdown", "system-search", "edit-find",
           "configure", "system-lock-screen", "system-log-out", "system-reboot", "system-suspend"}
STYLE_FILES = ["audio", "network", "notification", "preferences", "system"]

SVG_HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 22 22">'
            '<style id="current-color-scheme" type="text/css">.ColorScheme-Text{color:#232629;}</style>')


def base(name):
    """Strip variant suffixes that share one drawing."""
    name = re.sub(r"^\d+-\d+-", "", name)  # Plasma Style size variants, e.g. 16-16-audio-volume-low
    name = re.sub(r"(-symbolic-rtl|-rtl-symbolic|-symbolic|-rtl)$", "", name)
    name = re.sub(r"-profile-(balanced|performance|powersave)$", "", name)
    return re.sub(r"-(locked|limited)$", "", name)


def icon_for(name):
    b = base(name)
    for pattern, icon in RULES:
        if re.fullmatch(pattern, b):
            return icon
    return None


def glyph(src_dir, icon, x=0, y=0, size=22, cls="ColorScheme-Text"):
    """An Iconoir 24-unit line icon on a size-px cell with a 1/22 margin, as Breeze draws.

    "name@dim" draws it at 40 % (off states, like macOS); "wifi@N" keeps the dot and the N
    inner arcs and dims the rest, since Iconoir has no signal levels.
    """
    name, _, variant = icon.partition("@")
    svg = open(os.path.join(src_dir, name + ".svg")).read()
    body = re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S)[1].strip()
    if variant == "dim":
        body = f'<g opacity="0.4">{body}</g>'
    elif variant.isdigit():  # wifi.svg: dot, outer, middle, inner arc
        parts = re.findall(r"<path [^>]*/>", body)
        keep = [parts[0]] + parts[len(parts) - int(variant):] if int(variant) else [parts[0]]
        body = "".join(p if p in keep else p.replace("<path ", '<path opacity="0.3" ') for p in parts)
    m = size / 22
    return (f'<g class="{cls}" color="#232629" fill="none" stroke-width="1.5" '
            f'transform="translate({x + m:g} {y + m:g}) scale({size * 20 / 22 / 24:.6f})">{body}</g>')


NUM = r"(-?[\d.]+)"


def cell_of(el, ns):
    """The element's invisible full-size box, as (x, y, size), from a rect or a box-shaped path."""
    for c in el.iter():
        tag = c.tag.split("}")[-1]
        invisible = c.get("fill") == "none" or "fill:none" in (c.get("style") or "") or c.get("opacity") == "0"
        if not invisible:
            continue
        if tag == "rect" and c.get("width") == c.get("height"):
            return float(c.get("x", 0)), float(c.get("y", 0)), float(c.get("width"))
        if tag == "path":
            m = re.fullmatch(rf"m{NUM}[ ,]{NUM}h{NUM}v{NUM}h-?[\d.]+z", (c.get("d") or "").strip())
            if m and abs(float(m[3])) == abs(float(m[4])):
                return float(m[1]), float(m[2]), abs(float(m[3]))
            m = re.fullmatch(r"0?h([\d.]+)v\1h-\1z", (c.get("d") or "").strip())  # Breeze: box at the origin, no "m"
            if m:
                return 0.0, 0.0, float(m[1])
            m = re.fullmatch(rf"m{NUM}[ ,]{NUM}v{NUM}h{NUM}v-?[\d.]+z", (c.get("d") or "").strip())
            if m and abs(float(m[3])) == abs(float(m[4])):
                return float(m[1]), float(m[2]), abs(float(m[3]))
    return None


def write_theme(src_dir):
    dirs = {"status": "Status", "devices": "Devices", "actions": "Actions"}
    count = 0
    shutil.rmtree(THEME, ignore_errors=True)  # no stale icons from older rules
    for ctx in dirs:
        out = os.path.join(THEME, ctx, "symbolic")
        os.makedirs(out)
        for f in sorted(os.listdir(os.path.join(BREEZE_ICONS, ctx, "22"))):
            name = f[:-4]
            if ctx == "actions" and base(name) not in ACTIONS:
                continue
            icon = icon_for(name)
            if icon:
                with open(os.path.join(out, f), "w") as fh:
                    fh.write(SVG_HEAD + glyph(src_dir, icon) + "</svg>\n")
                count += 1
    sections = "".join(f"\n[{c}/symbolic]\nSize=22\nMinSize=8\nMaxSize=512\nContext={dirs[c]}\nType=Scalable\n" for c in dirs)
    with open(os.path.join(THEME, "index.theme"), "w") as fh:
        fh.write("[Icon Theme]\nName=Flexoki-Rams\nComment=Flexoki-Rams symbolic icons (Iconoir), over Breeze\n"
                 "Inherits=breeze,hicolor\nDirectories=" + ",".join(f"{c}/symbolic" for c in dirs)
                 + "\nFollowsColorScheme=true\n" + sections)
    return count


def write_style_icons(src_dir):
    ns = "http://www.w3.org/2000/svg"
    ET.register_namespace("", ns)
    os.makedirs(STYLE_ICONS, exist_ok=True)
    count = 0
    for name in STYLE_FILES:
        root = ET.fromstring(gzip.open(os.path.join(BREEZE_STYLE_ICONS, name + ".svgz")).read())
        for g in root.findall(f"{{{ns}}}g"):
            icon = icon_for(g.get("id", ""))
            cell = cell_of(g, ns)
            if not icon or cell is None:
                continue
            x, y, size = cell
            for child in list(g):
                g.remove(child)
            ET.SubElement(g, f"{{{ns}}}rect", x=f"{x:g}", y=f"{y:g}", width=f"{size:g}", height=f"{size:g}", fill="none")
            # volume above 100 %: same speaker, in the scheme's warning and error colors
            gid = g.get("id")
            cls = ("ColorScheme-NeutralText" if gid.endswith("-warning") else
                   "ColorScheme-NegativeText" if gid.endswith("-danger") else "ColorScheme-Text")
            g.append(ET.fromstring(glyph(src_dir, icon, x, y, size, cls).replace("<g ", f'<g xmlns="{ns}" ', 1)))
            count += 1
        with gzip.GzipFile(os.path.join(STYLE_ICONS, name + ".svgz"), "wb", mtime=0) as fh:
            fh.write(ET.tostring(root))
    return count


if __name__ == "__main__":
    src = sys.argv[1]
    print(f"icon theme: {write_theme(src)} icons; Plasma Style: {write_style_icons(src)} elements")
