#!/usr/bin/env python3
"""Generate the project's own wallpapers: one soft light on a flat Flexoki ground, nothing else.

  scripts/gerar-fundo.py           write src/fundos/*.jpg and src/sddm/flexoki-rams/fundo.jpg
  scripts/gerar-fundo.py --check   write nothing; fail if the committed files differ from the generator's output
                                   or exceed the size budget

Both are lit from the upper left. Dark: Flexoki black rising to base-900. Light: paper falling off to base-100.
A +-1 level noise (fixed seed) hides banding on 8-bit displays; the files stay small.
"""
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
# (name, ground, lit, light position as a fraction of width/height, size)
VARIANTS = [
    ("src/fundos/flexoki-rams-escuro.jpg", (0x10, 0x0F, 0x0F), (0x28, 0x27, 0x26), (0.28, 0.22), (2560, 1440)),
    ("src/fundos/flexoki-rams-claro.jpg", (0xE6, 0xE4, 0xD9), (0xFF, 0xFC, 0xF0), (0.28, 0.22), (2560, 1440)),
    ("src/sddm/flexoki-rams/fundo.jpg", (0x10, 0x0F, 0x0F), (0x28, 0x27, 0x26), (0.28, 0.22), (1920, 1080)),
]
MAX_BYTES = 400_000  # a wallpaper that costs more than this is not "light"


def render(ground, lit, pos, size):
    w, h = size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    # Distance from the light, in units of the diagonal, so the falloff is round on any aspect ratio.
    d = np.hypot(x - pos[0] * w, y - pos[1] * h) / np.hypot(w, h)
    t = np.clip(1 - d / 0.75, 0, 1) ** 2  # smooth falloff, zero beyond 0.75 of the diagonal
    img = np.array(ground, np.float32) + t[..., None] * (np.array(lit, np.float32) - np.array(ground, np.float32))
    img += np.random.default_rng(1).uniform(-1, 1, (h, w, 1)).astype(np.float32)
    return Image.fromarray(np.clip(np.rint(img), 0, 255).astype(np.uint8))


def encode(*args):
    buf = io.BytesIO()
    render(*args).save(buf, "JPEG", quality=92, optimize=True, subsampling=0)
    return buf.getvalue()


if __name__ == "__main__":
    check = "--check" in sys.argv
    for name, *args in VARIANTS:
        data = encode(*args)
        assert len(data) <= MAX_BYTES, f"{name}: {len(data)} bytes, over the {MAX_BYTES} budget"
        out = ROOT / name
        if check:
            assert out.exists() and out.read_bytes() == data, f"{name}: differs from the generator's output"
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
        print(f"{name}: {len(data)} bytes")
