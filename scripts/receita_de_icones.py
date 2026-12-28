#!/usr/bin/env python3
"""Compose the Flexoki-Rams application icons: plate, glass, light and shadow are always the same.

An icon is a plate and a few large flat layers, bottom first. Every layer gets a vertical gradient, a thin line of light on
its edge and a soft shadow; a layer with opacity below 1 is frosted glass. The standard KDE applications are drawn in
scripts/icones_padrao.py. For other applications the shapes come from their own logo; a logo too detailed for that is
first simplified by an image model into flat gray shapes over flat magenta. Logos and icons of third-party brands stay
out of the repository. tests/verificar-familia-de-icones.py checks the result.

Usage: scripts/receita_de_icones.py FAMILY.json OUT_DIR [NAME...]
FAMILY.json: {"app": {"logo": PNG, "plate": optional, "drawing": optional image over magenta,
  "layers": optional [{"color": HEX in the logo, "paint": [top, bottom] as HEX or tones such as "blue-400",
  "opacity": optional}, ...], bottom first}}. A layer is the part of the symbol closest to its color; without layers the
whole symbol is one white piece. Paths are relative to FAMILY.json.
Writes OUT_DIR/SIZE/app.png in every size and OUT_DIR/simbolos/app.png (where the object is, for the check).
"""
import argparse
import colorsys
import json
import os

import numpy as np
from PIL import Image, ImageFilter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TONES = json.load(open(os.path.join(REPO, "scripts/dados/flexoki-estendido.json")))["cores"]
SIDE, LOW, HIGH, SS = 512, 10, 502, 2  # drawn at twice the size, then reduced
SIZES = [16, 22, 24, 32, 40, 44, 48, 52, 56, 64, 72, 80, 96, 128, 192, 256, 512]
SPAN = 336  # longest side of an object traced from a logo; drawn ones stay near it
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)
tone = lambda name: TONES.get(name, name)
WHITE = ("FFFFFF", "E6E4D9")
# Plates, top to bottom, always inside one hue.
PLATES = {h: (tone(f"{h}-{a}"), tone(f"{h}-{b}")) for h, a, b in [
    ("red", 400, 600), ("orange", 400, 600), ("green", 400, 600), ("cyan", 400, 600), ("blue", 300, 600),
    ("purple", 300, 600), ("magenta", 300, 600)]}
PLATES |= {"paper": ("FFFFFF", "F2F0E5"), "shell": ("E6E4D9", "B7B5AC"), "stone": ("9F9D96", "575653"),
           "ink": ("575653", "1C1B1A"), "sky": (tone("blue-300"), tone("blue-100")),
           "dawn": (tone("orange-400"), tone("orange-150"))}
NEUTRAL = ("paper", "shell", "stone", "ink", "sky", "dawn")


def cut_out(drawing):
    """RGBA object from a neutral drawing over magenta: how much magenta a pixel holds is how transparent it is."""
    a = np.array(drawing.convert("RGB")).astype(float)
    # shortcut: assumes a neutral object, add a second key color when an object needs an accent
    spill = np.clip(np.minimum(a[..., 0], a[..., 2]) - a[..., 1], 0, 255)
    back = np.median(np.concatenate([spill[:8].ravel(), spill[-8:].ravel()]))
    if back < 120:
        raise ValueError("the drawing has no magenta background")
    alpha = np.clip((1 - spill / back - .06) / .88, 0, 1)
    gray = np.clip(a[..., 1] / np.maximum(alpha, .05), 0, 255)
    edge = alpha < .98  # mixed pixels take the tone of the solid ones beside them
    solid = Image.fromarray(np.where(edge, 0, gray).astype("uint8"))
    near = np.array(solid.filter(ImageFilter.MaxFilter(9)))
    gray = np.where(edge, near, gray).astype("uint8")
    return Image.merge("RGBA", [Image.fromarray(gray)] * 3 + [Image.fromarray((alpha * 255).astype("uint8"))])


def symbol_of(logo):
    """Mask of the drawing on a logo plate: what is light on a colored plate, or what stands out from a light one."""
    a = np.array(logo.convert("RGBA")).astype(float)
    color, solid = a[..., :3], a[..., 3] > 200
    h, w = solid.shape
    ring = np.zeros_like(solid)
    ring[h // 12:h - h // 12, w // 12:w - w // 12] = True
    ring[h // 7:h - h // 7, w // 7:w - w // 7] = False
    if not (ring & solid).any():  # no plate around the drawing
        return solid
    plate = np.median(color[ring & solid], 0)
    if plate.mean() > 170:
        return solid & (np.abs(color - plate).max(-1) > 90)
    return solid & (color.min(-1) > 150)


def pieces(spec, folder):
    """The object as [(mask, top, bottom, opacity)] and the whole symbol."""
    if "drawing" in spec:
        image = Image.open(os.path.join(folder, spec["drawing"]))
        thing = cut_out(image)
        color, symbol = np.array(thing)[..., :3].astype(float), np.array(thing)[..., 3] >= 128
    else:
        image = Image.open(os.path.join(folder, spec["logo"]))
        color, symbol = np.array(image.convert("RGB")).astype(float), symbol_of(image)
    layers = spec.get("layers", [{}])
    if len(layers) == 1:
        masks = [symbol]
    else:
        nearest = np.argmin([((color - rgb(l["color"])) ** 2).sum(-1) for l in layers], 0)
        masks = [symbol & (nearest == i) for i in range(len(layers))]
    return [(m, *l.get("paint", WHITE), l.get("opacity", 1)) for m, l in zip(masks, layers)], symbol


def framed(parts, symbol):
    """The parts moved to a square canvas where the symbol is centered and its longest side is SPAN."""
    ys, xs = np.where(symbol)
    if not len(xs):
        raise ValueError("the logo gave an empty symbol")
    half = max(np.ptp(xs), np.ptp(ys)) * SIDE / SPAN / 2
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    box = tuple(round(v) for v in (cx - half, cy - half, cx + half, cy + half))

    def move(m):  # enlarged, then smoothed and sharpened again so the steps of the logo's pixels do not show
        big = Image.fromarray(m.astype("uint8") * 255).crop(box).resize((SIDE * SS,) * 2, Image.Resampling.BICUBIC)
        return np.clip((np.array(big.filter(ImageFilter.GaussianBlur(3))) / 255 - .5) * 6 + .5, 0, 1)
    return [(move(m), *paint) for m, *paint in parts]


def hue_of(logo):
    """Plate for a logo: paper when its own plate is light, else its closest Flexoki hue, or ink when it has none."""
    a = np.array(logo.convert("RGBA").resize((96, 96))).reshape(-1, 4) / 255
    a = a[a[:, 3] > .5][:, :3]
    hsv = np.array([colorsys.rgb_to_hsv(*p) for p in a]).reshape(-1, 3)
    weight = hsv[:, 1] * hsv[:, 2]
    if len(a) and np.median(a.min(-1)) > .8:
        return "paper"
    if len(a) == 0 or np.mean(weight > .25) < .12:
        return "ink"
    bins = np.bincount((hsv[:, 0] * 36).astype(int) % 36, weight * (weight > .25), 36)
    top = np.argmax(bins + np.roll(bins, 1) + np.roll(bins, -1))
    near = (hsv[:, 0] - (top + .5) / 36 + .5) % 1 - .5  # signed distance to the main bin, around the color wheel
    close = np.abs(near) <= 1.5 / 36 + 1e-9
    main = ((top + .5) / 36 + np.average(near[close], weights=weight[close])) % 1
    base = {h: colorsys.rgb_to_hsv(*(rgb(TONES[f"{h}-400"]) / 255))[0] for h in PLATES if h not in NEUTRAL}
    return min(base, key=lambda h: min(abs(base[h] - main), 1 - abs(base[h] - main)))


def outline():
    """Coverage of the plate: straight sides and corners that bend in gradually (docs/ICON-STANDARD.md)."""
    half, corner, power = (HIGH - LOW) / 2 * SS, 169 * SS, 3.26
    away = np.abs(np.arange(SIDE * SS) + .5 - SIDE * SS / 2)
    bend = np.clip((away - half + corner) / corner, 0, None) ** power
    distance = (1 - (bend[:, None] + bend[None]) ** (1 / power)) * corner
    return np.clip(distance + .5, 0, 1)


PLATE = outline()


def blur(a, radius):
    image = Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8"))
    return np.array(image.filter(ImageFilter.GaussianBlur(radius * SS))) / 255


def lowered(a, dy):
    """The mask moved down by dy px (up when negative)."""
    out, d = np.zeros_like(a), abs(round(dy * SS))
    if dy > 0:
        out[d:] = a[:-d]
    else:
        out[:-d] = a[d:]
    return out


def gradient(mask, top, bottom):
    rows = np.where(mask.max(1) > .5)[0]
    t = np.clip((np.arange(len(mask)) - rows[0]) / max(1, rows[-1] - rows[0]), 0, 1)[:, None, None]
    return rgb(tone(top)) * (1 - t) + rgb(tone(bottom)) * t


def compose(plate_name, layers):
    """The 512 px icon from layers [(coverage at SIDE * SS px, top, bottom, opacity)]; opacity None: flat, no light."""
    top, bottom = PLATES[plate_name]
    light = rgb(bottom).mean() > 215
    mix = lambda under, over, a: under * (1 - a[..., None]) + over * a[..., None]
    image = gradient(PLATE, top, bottom) * np.ones((1, SIDE * SS, 1))
    shade, white = rgb(bottom) * .35, np.full(3, 255.)
    for mask, *paint, opacity in layers:
        mask = mask * PLATE
        if not (mask > .5).any():
            raise ValueError("a layer is empty or outside the plate")
        color = gradient(mask, *paint)
        if opacity is None:
            image = mix(image, color, mask)
            continue
        image = mix(image, shade, blur(lowered(mask, 8), 11) * (.20 if light else .30) * PLATE)
        image = mix(image, shade, blur(lowered(mask, 2), 2.5) * .16 * PLATE)
        if opacity < 1:  # frosted glass: what is behind shows through, blurred
            behind = np.stack([blur(image[..., i] / 255, 7) * 255 for i in range(3)], -1)
            color = behind * (1 - opacity) + color * opacity
        image = mix(image, color, mask)
        for dy, strength in ((2, .75), (-2, .22)):  # light on the upper edge, its reflection on the lower one
            image = mix(image, white, np.clip(mask - blur(lowered(mask, dy), 1.2), 0, 1) * mask * strength)
    image = mix(image, white, np.clip(PLATE - blur(lowered(PLATE, 1.5), .9), 0, 1) * PLATE * .55)
    if light:  # a hairline, or the plate dissolves into a light dock
        image = mix(image, rgb("878580"), np.clip(PLATE - blur(PLATE, 1), 0, 1) * PLATE * .5)
    else:
        image = mix(image, white, np.clip(PLATE - blur(lowered(PLATE, -1.5), .9), 0, 1) * PLATE * .18)
    shadow = blur(lowered(PLATE, 4), 4) * .28
    alpha = PLATE + shadow * (1 - PLATE)
    color = image * (PLATE / np.maximum(alpha, 1e-6))[..., None]
    out = Image.fromarray(np.dstack([np.clip(color, 0, 255), alpha * 255]).round().astype("uint8"), "RGBA")
    return out.resize((SIDE, SIDE), Image.Resampling.LANCZOS)


def sized(icon, size):
    """The icon at one size with the plate on whole pixels, as docs/ICON-STANDARD.md asks."""
    side = round(size * .96)
    low, step = (size - side) // 2, (HIGH - LOW) / side
    wide = Image.new("RGBA", (SIDE + 64, SIDE + 64))
    wide.paste(icon, (32, 32))
    start = 32 + LOW - low * step
    return wide.resize((size, size), Image.Resampling.LANCZOS, box=(start, start, start + size * step, start + size * step))


def save(name, plate, layers, out, largest=SIDE):
    """Write OUT/SIZE/name.png up to `largest` px and, for the full drawing, the mask the check reads."""
    icon = compose(plate, layers)
    for size in (s for s in SIZES if s <= largest):
        os.makedirs(os.path.join(out, str(size)), exist_ok=True)
        (icon if size == SIDE else sized(icon, size)).save(os.path.join(out, str(size), name + ".png"))
    if largest == SIDE:
        os.makedirs(os.path.join(out, "simbolos"), exist_ok=True)
        whole = np.max([mask for mask, *_ in layers], 0) * PLATE
        symbol = Image.fromarray((whole * 255).astype("uint8")).resize((SIDE, SIDE), Image.Resampling.BOX)
        symbol.point(lambda v: 255 if v > 127 else 0).save(os.path.join(out, "simbolos", name + ".png"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("family"), p.add_argument("out"), p.add_argument("names", nargs="*")
    o = p.parse_args()
    family, folder = json.load(open(o.family)), os.path.dirname(os.path.abspath(o.family))
    for name in o.names or family:
        if not {"plate", "logo"} & set(family[name]):
            raise SystemExit(f"{name}: a drawing without a logo needs a plate")
        plate = family[name].get("plate") or hue_of(Image.open(os.path.join(folder, family[name]["logo"])))
        try:
            save(name, plate, framed(*pieces(family[name], folder)), o.out)
        except ValueError as error:
            raise SystemExit(f"{name}: {error}")
        print(name, plate)
