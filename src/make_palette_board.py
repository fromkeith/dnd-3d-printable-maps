#!/usr/bin/env python3
"""Render docs/reference/nature/palette.json into a visual swatch board.

The JSON is the source of truth (R8); this PNG is a derived artifact. Run:

    python src/make_palette_board.py
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, "docs", "reference", "nature")
SRC = os.path.join(OUT_DIR, "palette.json")
OUT = os.path.join(OUT_DIR, "palette.png")


def hex_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def font(size):
    for name in ("consola.ttf", "segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def main():
    with open(SRC, encoding="utf-8") as f:
        data = json.load(f)
    mats = data["materials"]
    order = data.get("families", list(mats))

    W, row_h, pad = 1260, 108, 18
    H = 78 + row_h * len(order) + pad
    im = Image.new("RGB", (W, H), (22, 24, 28))
    d = ImageDraw.Draw(im)

    d.text((pad, 16), "Dwarven Vault - nature material families", fill=(232, 236, 242), font=font(26))
    d.text((pad, 48), "source: palette.json  |  swatches are albedo targets (sRGB)",
           fill=(150, 158, 168), font=font(14))

    for r, name in enumerate(order):
        m = mats[name]
        y = 78 + r * row_h
        d.rectangle([pad, y + 6, pad + 10, y + row_h - 10],
                    fill=hex_rgb(m["base_hex"]))
        d.text((pad + 22, y + 8), name, fill=(240, 244, 248), font=font(21))
        d.text((pad + 22, y + 38), m.get("description", ""),
               fill=(150, 158, 168), font=font(13))
        d.text((pad + 22, y + 60),
               f"rough {m['roughness'][0]:.2f}-{m['roughness'][1]:.2f}"
               f"   metal {m['metalness']:.2f}   Lab radius {m['lab_radius']:.0f}",
               fill=(120, 128, 138), font=font(12))

        sw = 112
        x = pad + 620
        for h in m["hex"]:
            d.rounded_rectangle([x, y + 14, x + sw - 10, y + 62], radius=8,
                                fill=hex_rgb(h), outline=(60, 64, 72), width=2)
            d.text((x + 4, y + 68), h.upper(), fill=(150, 158, 168), font=font(10))
            x += sw

    os.makedirs(OUT_DIR, exist_ok=True)
    im.save(OUT)
    print("wrote", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
