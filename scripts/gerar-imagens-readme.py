#!/usr/bin/env python3
"""Build the README images from real captures and from the color schemes.

  scripts/gerar-imagens-readme.py <dolphin-escuro.png> <dolphin-claro.png> <out-dir>

The two captures come from scripts/capturar-previas.sh. Writes into <out-dir>:
  hero.png            the dark and the light Dolphin window, each over its project wallpaper (src/fundos/)
  paleta-escura.png, paleta-clara.png   the surface ladder and the accent roles, read from src/color-schemes/
The windows are real captures of a headless KWin, composited over the wallpaper with a shadow: the headless session
has no wallpaper, panel or dock. They are not a full desktop screenshot.
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parent.parent
BOLD = "/usr/share/fonts/google-noto/NotoSans-Bold.ttf"
REGULAR = "/usr/share/fonts/google-noto/NotoSans-Regular.ttf"


def window_over_wallpaper(capture, wallpaper, size=(1280, 760)):
    shot = Image.open(capture).convert("RGB")
    # The headless desktop is pure black; the window is everything else.
    mask_src = shot.point(lambda v: 255 if v > 0 else 0).convert("L").point(lambda v: 255 if v else 0)
    box = mask_src.getbbox()
    win = shot.crop(box)
    radius = 12
    mask = Image.new("L", win.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, win.width - 1, win.height - 1), radius, fill=255)
    bg = Image.open(wallpaper).convert("RGB").resize(size, Image.LANCZOS)
    x, y = (size[0] - win.width) // 2, (size[1] - win.height) // 2
    shadow = Image.new("L", size, 0)
    shadow.paste(mask.point(lambda v: v * 0.55), (x, y + 18))
    shadow = shadow.filter(ImageFilter.GaussianBlur(28))
    bg.paste(Image.new("RGB", size, (0, 0, 0)), (0, 0), shadow)
    bg.paste(win, (x, y), mask)
    return bg


def parse_colors(path):
    groups, cur = {}, None
    for line in Path(path).read_text().splitlines():
        m = re.match(r"\[(.+?)\]$", line.strip())
        if m:
            cur = groups.setdefault(m.group(1), {})
        elif cur is not None and re.match(r"\w+=\d+,\d+,\d+$", line.strip()):
            k, v = line.strip().split("=")
            cur[k] = tuple(int(x) for x in v.split(","))
    return groups


def hexa(c):
    return "#%02X%02X%02X" % c


def luminance(c):
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2])


def ink(c):  # black or white label, whichever reads on the swatch
    return (16, 15, 15) if luminance(c) > 0.18 else (255, 252, 240)


def palette(scheme, out, title):
    g = parse_colors(scheme)
    win, btn, sel = g["Colors:Window"], g["Colors:Button"], g["Colors:Selection"]
    surfaces = [("Window", win["BackgroundNormal"]), ("Window alt", win["BackgroundAlternate"]),
                ("Button", btn["BackgroundNormal"]), ("Button alt", btn["BackgroundAlternate"]),
                ("Text", win["ForegroundNormal"]), ("Inactive", win["ForegroundInactive"])]
    accents = [("Selection", sel["BackgroundNormal"]), ("Link", win["ForegroundLink"]), ("Visited", win["ForegroundVisited"]),
               ("Positive", win["ForegroundPositive"]), ("Neutral", win["ForegroundNeutral"]), ("Negative", win["ForegroundNegative"])]
    cw, ch, pad, top = 200, 120, 12, 64
    w, h = pad + 6 * (cw + pad), top + 2 * (ch + pad) + 8
    page = (16, 15, 15) if scheme.name.endswith("Dark.colors") else (255, 252, 240)
    im = Image.new("RGB", (w, h), page)
    d = ImageDraw.Draw(im)
    d.text((pad, 18), title, font=ImageFont.truetype(BOLD, 26), fill=ink(page) if luminance(page) > 0.5 else (206, 205, 195))
    small, name_font = ImageFont.truetype(REGULAR, 15), ImageFont.truetype(BOLD, 17)
    for row, items in enumerate((surfaces, accents)):
        for i, (label, c) in enumerate(items):
            x, y = pad + i * (cw + pad), top + row * (ch + pad)
            d.rounded_rectangle((x, y, x + cw, y + ch), 12, fill=c, outline=(87, 86, 83) if luminance(c) < 0.03 else None)
            d.text((x + 14, y + ch - 52), label, font=name_font, fill=ink(c))
            d.text((x + 14, y + ch - 30), hexa(c), font=small, fill=ink(c))
    im.save(out, optimize=True)


def main(dark, light, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    left = window_over_wallpaper(dark, REPO / "src/fundos/flexoki-rams-escuro.jpg")
    right = window_over_wallpaper(light, REPO / "src/fundos/flexoki-rams-claro.jpg")
    hero = Image.new("RGB", (left.width * 2, left.height))
    hero.paste(left, (0, 0))
    hero.paste(right, (left.width, 0))
    hero.save(out / "hero.png", optimize=True)
    palette(REPO / "src/color-schemes/FlexokiRamsDark.colors", out / "paleta-escura.png", "Flexoki-Rams Dark")
    palette(REPO / "src/color-schemes/FlexokiRamsLight.colors", out / "paleta-clara.png", "Flexoki-Rams Light")
    for f in ("hero.png", "paleta-escura.png", "paleta-clara.png"):
        print(f, (out / f).stat().st_size // 1024, "KiB")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
