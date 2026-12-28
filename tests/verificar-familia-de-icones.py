#!/usr/bin/env python3
"""Reject application icons that break the Flexoki-Rams object family (icons written by scripts/receita_de_icones.py).

The family: large glass layers on one clean plate, objects on the same keylines, colors from the Flexoki palette, and the
plate on whole pixels in all sizes (docs/ICON-STANDARD.md). A scene that reaches the plate's edge has no keyline to
follow. It cannot tell whether an app is recognizable or an icon is beautiful: a person judges that.

Usage: tests/verificar-familia-de-icones.py OUT_DIR   (OUT_DIR/SIZE/name.png and OUT_DIR/simbolos/name.png)
       tests/verificar-familia-de-icones.py           (self-check: a good icon passes and bad ones are rejected)
"""
import glob
import os
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import icones_padrao as standard  # noqa: E402
import receita_de_icones as recipe  # noqa: E402

SIDE = recipe.SIDE
INSIDE = recipe.PLATE.reshape(SIDE, recipe.SS, SIDE, recipe.SS).mean((1, 3)) >= .5
PLATE_BOX = (recipe.LOW, recipe.LOW, recipe.HIGH, recipe.HIGH)


def linear(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def oklab(c):
    lms = linear(c) @ np.array([[.4122, .2119, .0883], [.5363, .6807, .2817], [.0514, .1074, .6300]])
    return np.cbrt(lms) @ np.array([[.2105, 1.9780, .0259], [.7936, -2.4286, .7828], [-.0041, .4506, -.8087]])


NEUTRALS = "FFFFFF FFFCF0 F2F0E5 E6E4D9 DAD8CE CECDC3 B7B5AC 9F9D96 878580 6F6E69 575653 403E3C 343331 282726 1C1B1A 100F0F"
PALETTE = oklab(np.array([recipe.rgb(v) for v in [*recipe.TONES.values(), *NEUTRALS.split()]]))


def bounds(mask):
    ys, xs = np.where(mask)
    if not len(xs):
        return None
    return [int(v) for v in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)]


def problems(image, symbol):
    """List of reasons to reject a 512 px icon; empty when it belongs. `symbol` is the mask of the intended object."""
    if image.size != (SIDE, SIDE):
        return [f"size {image.size}, expected {SIDE} px"]
    a, bad = np.array(image.convert("RGBA")).astype(float), []
    rgb, alpha = a[..., :3], a[..., 3]
    if np.mean((alpha >= 128) != INSIDE) > .002:
        bad.append("plate shape differs from the standard")
    if max(alpha[:4].max(), alpha[:, :4].max(), alpha[:, -4:].max()) > 24:
        bad.append("something is drawn outside the plate")
    if not symbol.any():
        return bad + ["empty symbol"]
    x0, y0, x1, y1 = bounds(symbol)
    light = linear(rgb) @ [.2126, .7152, .0722] + .05
    if any(a == b for a, b in zip((x0, y0, x1, y1), PLATE_BOX)):  # a scene
        dark, bright = np.percentile(light[INSIDE], (3, 97))
        contrast = bright / dark
    else:
        # The left margin of the plate holds no object, so it shows the plate's own gradient.
        side = rgb[150:362, 22:56].mean(1)
        if rgb[150:362, 22:56].std(1).max() > 5 or not 1 < side[0].mean() - side[-1].mean() < 70:
            bad.append("plate is not one clean gradient, lighter on top")
        if not 310 <= max(x1 - x0, y1 - y0) <= 362:
            bad.append(f"object spans {max(x1 - x0, y1 - y0)} px, expected 310 to 362")
        if abs(x0 + x1 - SIDE) > 24 or abs(y0 + y1 - SIDE) > 28:
            bad.append("object is off center")
        ground = np.interp(np.arange(SIDE), np.arange(150, 362), np.median(light[150:362, 22:56], 1))[:, None]
        contrast = np.percentile(np.maximum(light / ground, ground / light)[symbol], 75)
    if contrast < 3:
        bad.append(f"best quarter of the object reaches only {contrast:.1f}:1 against the plate")
    paint = oklab(rgb[symbol][::23])
    off = np.sqrt(((paint[:, None] - PALETTE) ** 2).sum(-1)).min(1)
    if np.mean(off < .06) < .9:
        bad.append(f"only {np.mean(off < .06):.0%} of the object is painted in Flexoki tones")
    return bad


def size_problems(out, name):
    bad = []
    for size in recipe.SIZES:
        path = os.path.join(out, str(size), name + ".png")
        if not os.path.exists(path):
            bad.append(f"no {size} px file")
            continue
        plate = round(size * .96)
        low = (size - plate) // 2
        image = Image.open(path).convert("RGBA")
        if image.size != (size, size):
            bad.append(f"{size} px file measures {image.size}")
            continue
        found = bounds(np.array(image)[..., 3] >= 128)
        if found != [low, low, low + plate, low + plate]:
            bad.append(f"{size} px plate at {found}, expected {[low, low, low + plate, low + plate]}")
    return bad


def name_problems(shipped):
    """Names that would answer for a Breeze icon: KIconLoader shortens an unknown name to a prefix."""
    breeze = {os.path.basename(f)[:-4] for f in glob.glob("/usr/share/icons/breeze/**/*.svg", recursive=True)}
    if not breeze:
        return ["icon names not checked: Breeze is not installed"]
    lost = sorted(b for b in breeze - set(shipped) if not b.endswith("-symbolic"))
    return [f"{n} would hide {b}" for n in sorted(shipped) for b in lost if b.startswith(n + "-")]


def self_check():
    big = SIDE * recipe.SS

    def drawn(points, color=recipe.WHITE):
        mask = Image.new("L", (big, big))
        ImageDraw.Draw(mask).polygon([(x * recipe.SS, y * recipe.SS) for x, y in points], fill=255)
        mask = np.array(mask) / 255
        return [(mask, *color, 1)], mask[::recipe.SS, ::recipe.SS] >= .5
    points = [(90, 100), (424, 170), (270, 280), (190, 414)]
    good, symbol = drawn(points)
    ink = ("282726", "1C1B1A")
    for plate in set(recipe.PLATES) - {"sky", "dawn"}:  # those two only carry scenes
        icon = recipe.compose(plate, drawn(points, ink if np.mean(recipe.rgb(recipe.PLATES[plate][1])) > 170 else recipe.WHITE)[0])
        assert not problems(icon, symbol), (plate, problems(icon, symbol))
    small, moved = ([(x / 2 + 128, y / 2 + 128) for x, y in points], [(x + 40, y) for x, y in points])
    scene = [(0, 300), (512, 300), (512, 512), (0, 512)]
    assert not problems(recipe.compose("ink", drawn(scene)[0]), drawn(scene)[1] & INSIDE)
    shrunk = Image.new("RGBA", (SIDE, SIDE))
    shrunk.paste(recipe.compose("blue", good).resize((448, 448)), (32, 32))
    for reason, icon, mask in [
            ("spans", recipe.compose("blue", drawn(small)[0]), drawn(small)[1]),
            ("off center", recipe.compose("blue", drawn(moved)[0]), drawn(moved)[1]),
            ("plate shape", shrunk, symbol), ("empty symbol", recipe.compose("blue", good), symbol & False),
            ("quarter", recipe.compose("orange", drawn(points, ("4385BE", "4385BE"))[0]), symbol),
            ("quarter", recipe.compose("paper", drawn(scene, ("CECDC3", "CECDC3"))[0]), drawn(scene)[1] & INSIDE),
            ("Flexoki tones", recipe.compose("ink", drawn(points, ("39FF14", "39FF14"))[0]), symbol)]:
        found = problems(icon, mask)
        assert any(reason in p for p in found), (reason, found)
    with tempfile.TemporaryDirectory() as out:
        recipe.save("good", "blue", good, out)
        assert not size_problems(out, "good"), size_problems(out, "good")
        path = os.path.join(out, "22/good.png")
        Image.open(path).transform((22, 22), Image.Transform.AFFINE, (1, 0, -1, 0, 1, 0)).save(path)
        Image.new("RGBA", (16, 16)).save(os.path.join(out, "16/good.png"))
        os.remove(os.path.join(out, "512/good.png"))
        assert len(size_problems(out, "good")) == 3, size_problems(out, "good")
    logo = Image.new("RGB", (120, 120), (240, 0, 40))  # its hue falls between two bins
    assert recipe.hue_of(logo) in ("red", "magenta")
    ImageDraw.Draw(logo).rectangle((40, 30, 80, 90), fill="white")
    bare = Image.new("RGBA", (120, 120))
    ImageDraw.Draw(bare).rectangle((40, 30, 80, 90), fill="#4385BE")
    drawing = Image.new("RGB", (120, 120), (255, 0, 255))
    ImageDraw.Draw(drawing).rectangle((40, 30, 80, 90), fill=(200, 200, 200))
    with tempfile.TemporaryDirectory() as folder:
        for image, kind in ((logo, "logo"), (bare, "logo"), (drawing, "drawing")):
            image.save(os.path.join(folder, "a.png"))
            (mask, *_), = recipe.framed(*recipe.pieces({kind: "a.png"}, folder))
            x0, y0, x1, y1 = bounds(mask >= .5)
            assert abs(y1 - y0 - recipe.SPAN * recipe.SS) < 24 and abs(x0 + x1 - big) < 24, (kind, x0, y0, x1, y1)
    assert set(standard.ALIASES) <= set(standard.ICONS) and set(standard.SMALL) <= set(standard.ICONS)
    if os.path.isdir("/usr/share/icons/breeze"):
        shipped = [*standard.ICONS, *(a for names in standard.ALIASES.values() for a in names)]
        assert not name_problems(shipped), name_problems(shipped)
        assert name_problems(["kmouth"]), "the name check no longer catches a known bad name"
    else:
        print("SKIPPED: icon names not checked, Breeze is not installed")
    print("ok: every plate passes and seven bad icons are rejected")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        self_check()
        sys.exit()
    out, failed = sys.argv[1], 0
    names = sorted(f[:-4] for f in os.listdir(os.path.join(out, "simbolos")) if f.endswith(".png"))
    for name in names:
        mask = np.array(Image.open(os.path.join(out, "simbolos", name + ".png")).convert("L")) > 0
        full = os.path.join(out, "512", name + ".png")
        found = (problems(Image.open(full), mask) if os.path.exists(full) else []) + size_problems(out, name)
        failed += bool(found)
        if found:
            print(f"REJECT {name}: " + "; ".join(found))
    shipped = {os.path.basename(f)[:-4] for f in glob.glob(os.path.join(out, "[0-9]*", "*.png"))}
    hidden = name_problems(shipped) + [f"{alias}: {p}" for alias in sorted(shipped - set(names)) for p in size_problems(out, alias)]
    for problem in hidden:
        print("REJECT name: " + problem)
    print(f"{len(names) - failed} of {len(names)} icons pass, each in {len(recipe.SIZES)} sizes")
    sys.exit(bool(failed or hidden or not names))
