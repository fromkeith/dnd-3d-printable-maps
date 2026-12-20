#!/usr/bin/env python3
"""Material families: the single source of truth for part colours (R8.1).

`build.py` bakes a deterministic per-vertex colour into every GLB mesh and writes
`web/materials.json` for the Three.js viewer. The viewer no longer hand-maintains a
parallel palette: it fetches the generated JSON for roughness/metalness/fallback
colour, while the per-vertex colour attribute carries the actual albedo.

Colour contract: this module works in sRGB 0..255 (the values a human types). The
GLB stores them in COLOR_0; the viewer converts COLOR_0 to linear once. Keep that
split: do not also bake linear values here or the model goes black.
"""
from __future__ import annotations

import json
import zlib
from pathlib import Path

import numpy as np

# Order matters: specific families first, then broad ones. The viewer's JSON keeps
# this order, and its match tokens use case-insensitive substring matching.
FAMILIES = [
    {
        "name": "base_primitive",
        "match": ["base_"],
        "color": "#B9B7B1",
        "roughness": 0.90,
        "metalness": 0.0,
        "variation": 0.0,
        "dirt": 0.0,
        "up_moss": 0.0,
        "moss_color": "#688040",
        "note": "unstyled base primitives: neutral grey, no theme relief",
    },
    {
        "name": "mossy_stone",
        "match": ["wall_mossy"],
        "color": "#8A8780",          # stone body; moss comes from the upward tint
        "roughness": 0.82,
        "metalness": 0.0,
        "variation": 0.18,
        "dirt": 0.12,
        "up_moss": 0.38,
        "moss_color": "#688040",
        "tint_color": "#A8A399",
        "tint": 0.10,
        "note": "weathered wall: stone faces, moss/lichen on upward surfaces",
    },
    {
        "name": "wall_boulder",
        "match": ["wall_boulder"],
        "color": "#3E403A",
        "roughness": 0.86,
        "metalness": 0.0,
        "variation": 0.22,
        "dirt": 0.10,
        "up_moss": 0.0,
        "note": "nature2 boulder outcrop wall: region-painted stone, moss, "
                "moss_dark and earth base",
    },
    {
        "name": "wall_log",
        "match": ["wall_log"],
        "color": "#6D5338",
        "roughness": 0.86,
        "metalness": 0.0,
        "variation": 0.24,
        "dirt": 0.12,
        "up_moss": 0.0,
        "note": "nature2 stacked-log wall: region-painted bark wood, pale "
                "end grain, moss, earth bank, clay stakes, dark rope bands",
    },
    {
        "name": "wall_brush",
        "match": ["wall_brush"],
        "color": "#2E5128",
        "roughness": 0.90,
        "metalness": 0.0,
        "variation": 0.26,
        "dirt": 0.10,
        "up_moss": 0.0,
        "note": "nature2 thicket wall: region-painted leaf/moss foliage, "
                "wood stems/limbs and earth bank",
    },
    {
        "name": "tree_trunk",
        "match": ["tree_trunk"],
        "color": "#6B4A32",
        "roughness": 0.78,
        "metalness": 0.0,
        "variation": 0.22,
        "dirt": 0.14,
        "up_moss": 0.10,
        "moss_color": "#688040",
        "tint_color": "#8A6546",
        "tint": 0.12,
        "note": "tree trunk/branches: aged wood with a little moss at the base",
    },
    {
        "name": "floor_moss",
        "match": ["floor_moss"],
        "color": "#8A8780",
        "roughness": 0.82,
        "metalness": 0.0,
        "variation": 0.20,
        "dirt": 0.08,
        "up_moss": 0.0,
        "raise_color": "#688040",
        "raise_below_top": 2.39,   # the whole moss mound above the flagstones
        "raise": 0.95,
        "note": "flagstone floor; raised moss cushions are tinted by geometry height",
    },
    {
        "name": "floor_maple",
        "match": ["floor_maple"],
        "color": "#4A2E1A",
        "roughness": 0.90,
        "metalness": 0.0,
        "variation": 0.42,
        "dirt": 0.10,
        "up_moss": 0.0,
        "raise_color": "#D08A30",
        "raise_below_top": 1.40,   # every leaf above the dark mat
        "raise": 0.75,
        "tint_color": "#A04020",
        "tint": 0.35,
        "note": "whole maple-leaf pile: dark leaf mat, orange top leaves",
    },
    {
        "name": "floor_litter",
        "match": ["floor_litter"],
        "color": "#473E32",
        "roughness": 0.92,
        "metalness": 0.0,
        "variation": 0.26,
        "dirt": 0.08,
        "up_moss": 0.0,
        "note": "leaf-litter carpet: soil base; leaves, patches and veins are "
                "region-painted (REGION_PALETTE) from the locked concept",
    },
    {
        "name": "floor_bedrock",
        "match": ["floor_bedrock"],
        "color": "#8A8780",
        "roughness": 0.86,
        "metalness": 0.0,
        "variation": 0.20,
        "dirt": 0.10,
        "up_moss": 0.0,
        "note": "bedrock slab (the concept's floor_moss): grey stone; dark "
                "pebble chips and moss cushions are region-painted",
    },
    {
        "name": "floor_grass",
        "match": ["floor_grass"],
        "color": "#708631",
        "roughness": 0.92,
        "metalness": 0.0,
        "variation": 0.24,
        "dirt": 0.08,
        "up_moss": 0.0,
        "note": "round-2 grass turf: relief heightfield turf patches + chunky "
                "fused tufts; colours are region-painted",
    },
    {
        "name": "floor_earth",
        "match": ["floor_earth"],
        "color": "#473E32",
        "roughness": 0.92,
        "metalness": 0.0,
        "variation": 0.24,
        "dirt": 0.08,
        "up_moss": 0.0,
        "note": "round-2 packed earth tile: raised earth patches, damp "
                "hollows, hairline grooves, pebbles/clods; region-painted",
    },
    {
        "name": "floor_meadow",
        "match": ["floor_meadow"],
        "color": "#708631",
        "roughness": 0.92,
        "metalness": 0.0,
        "variation": 0.24,
        "dirt": 0.08,
        "up_moss": 0.0,
        "note": "round-2 daisy-drift meadow: relief turf + chunky tufts, "
                "printable flowers; region-painted",
    },

    {
        # a door leaf is wood, not foliage: "leaf" also matches the moss family,
        # which is why this narrow family must come first (R8.1: one colour
        # source, no per-part patches in geometry code).
        "name": "door_leaf",
        "match": ["door_single_leaf", "door_leaf"],
        "color": "#6B4A32",
        "roughness": 0.80,
        "metalness": 0.0,
        "variation": 0.20,
        "dirt": 0.12,
        "up_moss": 0.0,
        "tint_color": "#8A6546",
        "tint": 0.12,
        "note": "oak door leaf with iron bands: the moving part of a doorway",
    },
    {
        "name": "moss",
        "match": ["moss", "vine", "leaf", "litter", "grass", "tuft", "bush", "tree"],
        "color": "#688040",
        "roughness": 0.92,
        "metalness": 0.0,
        "variation": 0.30,
        "dirt": 0.10,
        "up_moss": 0.0,
        "tint_color": "#9A8A55",
        "tint": 0.18,
        "note": "bright damp moss / foliage; not a dark green coat",
    },
    {
        "name": "gold",
        "match": ["gold", "treasure"],
        "color": "#B28C3C",
        "roughness": 0.32,
        "metalness": 1.0,
        "variation": 0.08,
        "dirt": 0.03,
        "up_moss": 0.0,
        "note": "treasure/brass; the only saturated metal in the set",
    },
    {
        "name": "metal",
        "match": ["steel", "iron", "vault", "grate", "brazier"],
        "color": "#5C6067",
        "roughness": 0.44,
        "metalness": 0.72,
        "variation": 0.10,
        "dirt": 0.06,
        "up_moss": 0.0,
        "note": "blued iron / steel",
    },
    {
        "name": "mossy_log",
        "match": ["log"],
        "color": "#704E34",
        "roughness": 0.80,
        "metalness": 0.0,
        "variation": 0.22,
        "dirt": 0.14,
        "up_moss": 0.30,
        "moss_color": "#688040",
        "tint_color": "#8A6546",
        "tint": 0.12,
        "note": "fallen log: aged wood with moss on the upper side",
    },
    {
        "name": "wood",
        "match": ["wood", "plank", "log", "chest", "barrel", "table",
                  "cupboard", "door_leaf"],
        "color": "#704E34",
        "roughness": 0.78,
        "metalness": 0.0,
        "variation": 0.22,
        "dirt": 0.14,
        "up_moss": 0.06,
        "moss_color": "#688040",
        "tint_color": "#8A6546",
        "tint": 0.12,
        "note": "aged oak; mid brown with darker fissures",
    },
    {
        "name": "cloth",
        "match": ["carpet", "rug", "cloth"],
        "color": "#7C403A",
        "roughness": 0.90,
        "metalness": 0.0,
        "variation": 0.16,
        "dirt": 0.08,
        "up_moss": 0.0,
        "note": "faded madder red / dyed textile",
    },
    {
        "name": "floor_gravel",
        "match": ["floor_gravel"],
        "color": "#5A4632",
        "roughness": 0.92,
        "metalness": 0.0,
        "variation": 0.26,
        "dirt": 0.05,
        "up_moss": 0.02,
        "raise_color": "#8A8780",
        "raise_below_top": 1.77,   # the whole pebble bed above the soil
        "raise": 0.90,
        "tint_color": "#7A6248",
        "tint": 0.15,
        "note": "soil with raised embedded pebbles tinted by geometry height",
    },
    {
        "name": "dirt",
        "match": ["dirt", "soil", "earth", "sand"],
        "color": "#4E3A28",
        "roughness": 0.92,
        "metalness": 0.0,
        "variation": 0.35,
        "dirt": 0.05,
        "up_moss": 0.04,
        "moss_color": "#688040",
        "tint_color": "#7A6248",
        "tint": 0.15,
        "raise_color": "#8A8780",
        "raise_below_top": 0.22,   # only the clod/crumb peaks above the soil
        "raise": 0.80,
        "note": "loose soil with clods/crumbs and a few distinct embedded stones",
    },
    {
        "name": "stone",
        "match": ["floor", "stone", "wall", "column", "dais", "platform", "stair",
                  "sarcophagus", "statue", "frieze", "fireplace", "rubble",
                  "pilaster", "jamb", "arch", "crypt", "niche", "window", "door"],
        "color": "#8A8780",
        "roughness": 0.80,
        "metalness": 0.0,
        "variation": 0.16,
        "dirt": 0.10,
        "up_moss": 0.12,
        "moss_color": "#688040",
        "tint_color": "#A8A399",
        "tint": 0.10,
        "note": "warm granite / flagstone / carved vault stone",
    },
]

FALLBACK = {
    "name": "fallback",
    "match": [],
    "color": "#8A857B",
    "roughness": 0.80,
    "metalness": 0.0,
    "variation": 0.0,
    "dirt": 0.0,
    "up_moss": 0.0,
}

# ---- region paint (nature2 art-first floors) ------------------------------
# A builder may label each vertex of its as-built mesh with one semantic
# material token (mesh.metadata["region_idx"]). The hexes live ONLY here, so
# materials.py stays the one colour source (R8.1); the geometry code names
# the token, never a colour. Values are the MAT palette of the locked 2D
# concept (docs/reference/nature2/palette.json + canvas/facet.html).
# NOTE: the 5-ft grid is NOT painted: it is the shared modelled chamfered
# joint cut by `geo.grid_channel_cuts` (R7.15). The palette only colours real
# material regions (soil, leaves, roots, pebbles, moss, stones, leaf veins).
REGION_TOKENS = ("soil", "wood", "leaf", "moss", "stone", "pebble", "pale", "vein",
                 "moss_dark", "gold", "damp", "earth", "clay", "cliff",
                 "moss_wall", "bush", "bush_dark")
REGION_PALETTE = {
    "soil":      "#473E32",
    "wood":      "#6D5338",
    "leaf":      "#5A9738",
    "moss":      "#708631",
    "stone":     "#8A8780",
    "pebble":    "#3A2E20",
    "pale":      "#D8D2C0",
    "vein":      "#3B3424",
    "moss_dark": "#5E6D2C",   # base olive turf / moss on stone & logs
    "gold":      "#D2AC58",   # flower gold (pale-yellow bloom centres)
    "damp":      "#3A3026",   # damp hollow on packed earth
    "earth":     "#514133",   # packed-earth ground (between soil and wood)
    "clay":      "#7A5F3F",   # raised clay clods on packed earth
    "cliff":     "#3E403A",   # boulder outcrop wall rock (dark granite)
    "moss_wall": "#2F3D19",   # muted moss/lichen on wall boulders & logs
    "bush":      "#2E5128",   # mid green thicket foliage
    "bush_dark": "#1D341B",   # shaded thicket foliage / body
}


def region_index(token: str) -> int:
    """Label id a builder stores per vertex for REGION_TOKENS[token]."""
    return REGION_TOKENS.index(token)


def hex_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


def family_for(name: str) -> dict:
    n = (name or "").lower()
    for fam in FAMILIES:
        for token in fam["match"]:
            if token in n:
                return fam
    return FALLBACK


def base_rgba(name: str) -> tuple[int, int, int, int]:
    r, g, b = hex_rgb(family_for(name)["color"]).astype(int)
    return int(r), int(g), int(b), 255


def _noise(p: np.ndarray, seed: float) -> np.ndarray:
    """Smooth deterministic 0..1 value noise from vertex positions (mm)."""
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    n = (np.sin(0.09 * x + 0.07 * y + 0.11 * z + seed * 1.7)
         + 0.50 * np.sin(0.21 * x - 0.17 * y + 0.19 * z + seed * 3.1)
         + 0.25 * np.sin(0.47 * x + 0.39 * y - 0.43 * z + seed * 5.3))
    return np.clip((n + 1.75) / 3.50, 0.0, 1.0)


def vertex_colors(mesh, name: str) -> np.ndarray:
    """Per-vertex RGBA (sRGB bytes) for a mesh in its print/assembly frame.

    base family colour
      x smooth position noise (meso variation)
      x lower-z dirt gradient
      + moss tint on upward-facing vertices (stone/wood/dirt/mossy_stone)
      + raise tint on the top `raise_below_top` mm (pebbles, leaves, clods)
    """
    fam = family_for(name)
    verts = np.asarray(mesh.vertices, dtype=np.float64)
    if len(verts) == 0:
        return np.zeros((0, 4), dtype=np.uint8)

    base = hex_rgb(fam["color"])
    seed = (zlib.crc32((name or "").encode()) % 10007) / 97.0
    n = _noise(verts, seed)
    var = float(fam.get("variation", 0.0))

    # optional per-vertex region labels from the builder (R8.1: palette above)
    reg = getattr(mesh, "metadata", None) or {}
    idx = reg.get("region_idx") if isinstance(reg, dict) else None
    painted = idx is not None and len(idx) == len(verts)
    if painted:
        pal = np.array([hex_rgb(REGION_PALETTE[t]) for t in REGION_TOKENS])
        base_map = pal[np.clip(np.asarray(idx, dtype=int), 0, len(pal) - 1)]
    else:
        base_map = np.broadcast_to(base, (len(verts), 3))
    col = base_map * (1.0 + var * (n - 0.5) * 2.0)[:, None]

    z = verts[:, 2]
    zmin, zmax = float(z.min()), float(z.max())
    zt = (z - zmin) / max(zmax - zmin, 1e-9)
    dirt = float(fam.get("dirt", 0.0))
    if painted:
        # region-painted parts carry explicit semantic colours; keep only a
        # light dirt gradient so the bottom of the skirt/plinth darkens
        col *= (1.0 - 0.5 * dirt * (1.0 - zt))[:, None]
    else:
        col *= (1.0 - dirt * (1.0 - zt))[:, None]
    if painted:
        rgba = np.column_stack([np.clip(col, 0, 255), np.full(len(col), 255.0)])
        return rgba.astype(np.uint8)

    moss = float(fam.get("up_moss", 0.0))
    if moss > 0.0:
        try:
            nz = np.asarray(mesh.vertex_normals, dtype=np.float64)[:, 2]
        except Exception:
            nz = np.zeros(len(verts))
        up = np.clip((nz - 0.35) / 0.55, 0.0, 1.0)
        mcol = hex_rgb(fam.get("moss_color", "#688040"))
        col = col * (1.0 - up[:, None] * moss) + mcol[None, :] * up[:, None] * moss

    tint = float(fam.get("tint", 0.0))
    if tint > 0.0:
        tc = hex_rgb(fam.get("tint_color", fam["color"]))
        tn = _noise(verts * 0.75 + 5.0, seed + 9.0)
        col = col * (1.0 - tint * tn[:, None]) + tc[None, :] * (tint * tn[:, None])

    rz = fam.get("raise_below_top")
    if rz is not None:
        # measured from the part's own top, not an absolute z: a surface moves
        # up when it stops carrying its own base (two-part tiles), and the tint
        # must stay on the same feature (R8.1: nothing re-typed per conversion).
        ramp = np.clip((z - (zmax - float(rz))) / 0.25, 0.0, 1.0)
        amt = float(fam.get("raise", 1.0)) * ramp
        rc = hex_rgb(fam.get("raise_color", fam["color"]))
        col = col * (1.0 - amt[:, None]) + rc[None, :] * amt[:, None]

    rgba = np.column_stack([np.clip(col, 0, 255), np.full(len(col), 255.0)])
    return rgba.astype(np.uint8)


def apply_to_mesh(mesh, name: str) -> None:
    mesh.visual.vertex_colors = vertex_colors(mesh, name)


def viewer_json() -> dict:
    """Generated bridge for web/viewer_glb.html (no hand-maintained palette)."""
    return {
        "source": "src/materials.py",
        "families": [
            {k: v for k, v in fam.items() if k != "note"}
            for fam in FAMILIES
        ],
        "fallback": {k: v for k, v in FALLBACK.items() if k != "note"},
        "regions": {"tokens": list(REGION_TOKENS),
                    "palette": dict(REGION_PALETTE)},
    }


def write_viewer_json(path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(viewer_json(), indent=2), encoding="utf-8")
    return p
