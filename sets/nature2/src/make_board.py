"""Build the ``nature2`` moodboard and a photo-derived palette.

Reads the curated selection written by ``gather_refs.py select``
(``docs/reference/nature2/refs.json``) and produces:

- ``board.png``   labelled contact sheet of the 12 references
- ``palette.json`` colour clusters sampled from the photographs

The palette is *measured from the art*, not invented — the same principle the
set is testing. It is a starting point for ``materials.py``; re-sample once the
concept sheets exist, because they add stone/ruin colour the photo board lacks.

    python sets/nature2/src/make_board.py
"""

from __future__ import annotations

import colorsys
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
REF_DIR = os.path.join(ROOT, "docs", "reference", "nature2")
REFS_JSON = os.path.join(REF_DIR, "refs.json")

# subject -> colour family. A subject can feed more than one family; moss is
# sampled separately because the boulder photo is dominated by its moss cap.
FAMILIES = {
    "wood": ["oak_bark", "fallen_log", "tree_stump"],
    "leaf": ["canopy", "fern", "ivy", "grass_tuft"],
    "moss": ["mossy_boulder"],
    "soil": ["leaf_litter", "forest_path", "roots"],
    "fungus": ["mushrooms"],
}

FAMILY_META = {
    "wood": ("aged bark, logs and cut timber; mid brown with grey weathering",
             (0.70, 0.85), 0.0),
    "leaf": ("deciduous foliage; olive to yellow-green, never a flat dark green",
             (0.80, 0.92), 0.0),
    "moss": ("damp moss cushion; yellow-green, brighter than the stone beneath",
             (0.85, 0.95), 0.0),
    "soil": ("leaf litter, damp earth and worn path; warm brown value range",
             (0.85, 0.95), 0.0),
    "fungus": ("pale mushroom caps; warm off-white to tan, low saturation",
               (0.75, 0.90), 0.0),
}

# Which cluster represents the material, when "most common" is the wrong pick
# (context still leaks into the crop). hue range in degrees, plus sat/value
# bounds. This is an explicit, inspectable rule - not a hand-picked colour.
PREFER = {
    "wood":   {"hue": (15, 50),  "sat": (0.20, 0.85), "val": (0.18, 0.85),
               "rank": "sat"},
    "leaf":   {"hue": (60, 150), "sat": (0.20, 0.90), "val": (0.15, 0.90),
               "rank": "sat"},
    "moss":   {"hue": (55, 120), "sat": (0.30, 1.00), "val": (0.20, 0.90),
               "rank": "sat"},
    "soil":   {"hue": (10, 55),  "sat": (0.12, 0.60), "val": (0.10, 0.70),
               "rank": "sat"},
    "fungus": {"hue": (20, 120), "sat": (0.00, 0.35), "val": (0.50, 1.00),
               "rank": "val"},
}


def _font(size: int, bold: bool = False):
    names = ("seguisb.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")
    for name in names:
        path = os.path.join(os.environ.get("WINDIR", r"C:\Windows"),
                            "Fonts", name)
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _hex(rgb) -> str:
    return "#%02X%02X%02X" % tuple(int(v) for v in rgb[:3])


def _value(rgb) -> float:
    return max(rgb) / 255.0


def board(items: list[dict], cols: int = 3, cell_w: int = 532,
          img_h: int = 400) -> str:
    margin, gutter, cap_h, title_h = 24, 18, 52, 104
    rows = (len(items) + cols - 1) // cols
    width = margin * 2 + cols * cell_w + (cols - 1) * gutter
    height = title_h + rows * (img_h + cap_h) + (rows - 1) * gutter + 46
    out = Image.new("RGB", (width, height), "#f4f1ea")
    d = ImageDraw.Draw(out)

    d.text((margin, 22), "nature2  ·  temperate woodland reference board",
           fill="#241f19", font=_font(30, bold=True))
    d.text((margin, 62),
           "12 licensed Wikimedia Commons photographs  ·  art-first set  ·  "
           "stylised hand-painted direction",
           fill="#6b6155", font=_font(16))

    f_sub = _font(19, bold=True)
    f_why = _font(14)
    for i, it in enumerate(items):
        x = margin + (i % cols) * (cell_w + gutter)
        y = title_h + (i // cols) * (img_h + cap_h + gutter)
        d.rectangle([x, y, x + cell_w, y + img_h], fill="#e7e2d8")
        with Image.open(os.path.join(ROOT, it["dest"])) as im:
            im = im.convert("RGB")
            im.thumbnail((cell_w - 10, img_h - 10), Image.LANCZOS)
            out.paste(im, (x + (cell_w - im.width) // 2,
                           y + (img_h - im.height) // 2))
        d.text((x + 2, y + img_h + 7), it["subject"], fill="#241f19", font=f_sub)
        d.text((x + 2, y + img_h + 30), it["why"], fill="#6b6155", font=f_why)
        d.text((x + cell_w - 2, y + img_h + 7), it["license"],
               fill="#8a8074", font=f_why, anchor="ra")

    d.text((margin, height - 34),
           "Sources and licences: SOURCES.md  ·  pipeline: README.md  ·  "
           "concept sheets: concept/",
           fill="#8a8074", font=_font(14))
    path = os.path.join(REF_DIR, "board.jpg")
    out.convert("RGB").save(path, quality=86, optimize=True, progressive=True)
    return path


def _clusters(paths: list[str], n: int = 6) -> list[tuple[tuple[int, int, int], int]]:
    """Median-cut palette of the combined pixels, as (rgb, share) pairs."""
    tiles = []
    for rel in paths:
        with Image.open(os.path.join(ROOT, rel)) as im:
            im = im.convert("RGB")
            w, h = im.size
            # centre 60%: the subject, not the surroundings
            im = im.crop((int(w * 0.20), int(h * 0.20),
                          int(w * 0.80), int(h * 0.80)))
            tiles.append(im.resize((160, 160), Image.LANCZOS))
    if not tiles:
        return []
    combined = Image.new("RGB", (160 * len(tiles), 160))
    for i, tile in enumerate(tiles):
        combined.paste(tile, (i * 160, 0))
    q = combined.quantize(colors=n, method=Image.MEDIANCUT)
    pal = q.getpalette()[: n * 3]
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)
    out = []
    for count, idx in counts:
        rgb = tuple(pal[idx * 3: idx * 3 + 3])
        lum = sum(rgb) / 3
        if lum < 40 or lum > 240:  # drop cast shadow / blown highlight
            continue
        out.append((rgb, count / total))
    if len(out) < 3:  # very flat source; keep the raw clusters
        out = [(tuple(pal[i * 3: i * 3 + 3]), c / total)
               for c, i in counts]
    norm = sum(w for _, w in out) or 1.0
    return [(rgb, w / norm) for rgb, w in out]


def _lab_radius(colors: list[tuple[tuple[int, int, int], int]]) -> float:
    """A spread proxy: larger when the family has more hue/value variety."""
    if not colors:
        return 18.0
    lums = [sum(c) / 3 for c, _ in colors]
    spread = max(lums) - min(lums)
    sat = max(colorsys.rgb_to_hsv(*(v / 255 for v in c))[1] for c, _ in colors)
    return round(12.0 + spread / 16.0 + sat * 6.0, 1)


def _pick_base(fam: str, colors: list[tuple[tuple[int, int, int], int]]):
    """Choose the representative cluster for a material family."""
    rule = PREFER.get(fam)
    if not rule:
        return colors[0][0]
    matches = []
    for rgb, share in colors:
        h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
        h *= 360
        if (rule["hue"][0] <= h <= rule["hue"][1]
                and rule["sat"][0] <= s <= rule["sat"][1]
                and rule["val"][0] <= v <= rule["val"][1]):
            matches.append((s, share, rgb))
    if not matches:
        return colors[0][0]
    if rule.get("rank") == "sat_low":
        matches.sort(key=lambda m: (m[0], -m[1]))
    elif rule.get("rank") == "val":
        matches.sort(key=lambda m: (-_value(m[2]), -m[1]))
    else:  # most characteristic = most saturated, then most common
        matches.sort(key=lambda m: (-m[0], -m[1]))
    return matches[0][2]


def palette(items: list[dict]) -> str:
    by_subject = {it["subject"]: it["dest"] for it in items}
    data = {
        "note": (
            "nature2 colour clusters sampled from the licensed photo board. "
            "Art-first: measured, not invented. Re-sample after the concept "
            "sheets add stone/ruin colour. Shape matches docs/reference/nature/"
            "palette.json so materials.py can consume it later."
        ),
        "source": "docs/reference/nature2/refs + refs.json",
        "families": {},
        "subjects": {},
    }
    for fam, subjects in FAMILIES.items():
        paths = [by_subject[s] for s in subjects if s in by_subject]
        colors = _clusters(paths)
        if not colors:
            continue
        desc, rough, metal = FAMILY_META[fam]
        data["families"][fam] = {
            "description": desc,
            "source_subjects": subjects,
            "base_hex": _hex(_pick_base(fam, colors)),
            "hex": [_hex(c) for c, _ in colors],
            "share": [round(w, 3) for _, w in colors],
            "lab_radius": _lab_radius(colors),
            "roughness": list(rough),
            "metalness": metal,
        }
    for it in items:
        colors = _clusters([it["dest"]], n=5)
        data["subjects"][it["subject"]] = {
            "hex": [_hex(c) for c, _ in colors],
            "share": [round(w, 3) for _, w in colors],
        }

    # stone is deliberately not sampled: the photo board has no clean stone
    # subject, and the concept wall sheet is the right source. A made-up
    # "provisional" cluster would be worse than none.

    path = os.path.join(REF_DIR, "palette.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    return path


def main() -> int:
    if not os.path.exists(REFS_JSON):
        raise SystemExit("no refs.json: run `gather_refs.py select ...` first")
    with open(REFS_JSON, encoding="utf-8") as fh:
        items = json.load(fh)
    b = board(items)
    p = palette(items)
    print("board   ->", os.path.relpath(b, ROOT))
    print("palette ->", os.path.relpath(p, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
