"""Base primitives: unstyled functional envelopes with the standard connectors.

Read `docs/BASES.md` before cloning these into a new theme or piece type.

A base is ONLY the envelope + connector/opening cuts:
  - footprints and heights from the OpenForge spec,
  - magnet pockets, door slots, window/firebox openings,
  - no ashlar, planks, rivets, moss, runes, or paint-level relief.

Themes/variations are made by taking a base and adding a style pass (the styled
`geo.wall_*` / `geo.floor_*` builders are examples), or by combining bases into
new piece types. Every base uses the same `geo` primitives as the styled pieces,
so connectors and spec dimensions match exactly.
"""
import numpy as np
import trimesh
from shapely.geometry import Point, box as shp_box
from trimesh.boolean import union, difference

import params as P
import geo


def _clean(body, cuts):
    return difference([body, union(cuts, engine="manifold")], engine="manifold")


def _side_pockets(x, cuts):
    """Two long-side magnet pockets at the given x (for short fillers)."""
    r, depth, cl = P.MAG_R, P.MAG_DEPTH, P.MAG_CLEAN
    for sign in (1, -1):
        c = geo.cyl_axis("Y", r, -(depth + cl), 0)
        c.apply_translation([x, sign * (P.WALL_T / 2 - depth + (depth + cl) / 2), P.MAG_Z])
        cuts.append(c)


# ------------------------------------------------------------------- floors
def floor_base():
    body = geo.box(-P.TILE / 2, P.TILE / 2, -P.TILE / 2, P.TILE / 2, 0, P.BASE_H)
    return _clean(body, geo.magnet_cutters(P.TILE, P.TILE))


# -------------------------------------------------------------------- walls
def wall_base(length=P.TILE, height=P.WALL_TOTAL):
    body = geo.wall_body(length, height)
    edges = ("+x", "-x") if length < 40 else ("+x", "-x", "+y", "-y")
    return _clean(body, geo.magnet_cutters(length, P.WALL_T, edges=edges))


def wall_long_base():
    return wall_base(3 * P.GRID, P.WALL_TOTAL)


def wall_half_base():
    return wall_base(P.TILE, P.BASE_H + P.WALL_H / 2)


def wall_end_base():
    """1in wall ending in a finished edge; magnet on the connecting end only."""
    body = geo.wall_body(P.GRID, P.WALL_TOTAL)
    cuts = []
    r, depth, cl = P.MAG_R, P.MAG_DEPTH, P.MAG_CLEAN
    c = geo.cyl_axis("X", r, -(depth + cl), 0)
    c.apply_translation([-(P.GRID / 2 - depth + (depth + cl) / 2), 0, P.MAG_Z])
    cuts.append(c)
    _side_pockets(0.0, cuts)
    return _clean(body, cuts)


def corner_base():
    """L corner that wraps a 2x2 tile (63.5 body, 50.8 clear opening)."""
    L = P.TILE + P.WALL_T
    t = P.WALL_T
    inset = L / 2 - t / 2
    horiz = geo.wall_body(L)
    horiz.apply_translation([0, -inset, 0])
    vert = geo.wall_body(L)
    vert.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1]))
    vert.apply_translation([-inset, 0, 0])
    body = union([horiz, vert], engine="manifold")
    cuts = []
    r, depth, cl = P.MAG_R, P.MAG_DEPTH, P.MAG_CLEAN
    c = geo.cyl_axis("X", r, -(depth + cl), 0)
    c.apply_translation([L / 2 - depth + (depth + cl) / 2, -inset, P.MAG_Z])
    cuts.append(c)
    c = geo.cyl_axis("Y", r, -(depth + cl), 0)
    c.apply_translation([-inset, L / 2 - depth + (depth + cl) / 2, P.MAG_Z])
    cuts.append(c)
    inner = -L / 2 + t
    centre = inner + P.TILE / 2
    c = geo.cyl_axis("X", r, -(depth + 2), 0)
    c.apply_translation([inner - depth / 2, centre, P.MAG_Z])
    cuts.append(c)
    c = geo.cyl_axis("Y", r, -(depth + 2), 0)
    c.apply_translation([centre, inner - depth / 2, P.MAG_Z])
    cuts.append(c)
    return _clean(body, cuts)


# -------------------------------------------------------------------- doors
def door_double_base():
    """2in drop-in double/wide doorway: gabled opening + slot + threshold groove."""
    body = geo.wall_body()
    cuts = geo.magnet_cutters(P.TILE, P.WALL_T)
    hw = P.DOOR_W / 2
    poly = [(-hw, P.DOOR_CUT_BOTTOM), (hw, P.DOOR_CUT_BOTTOM),
            (hw, P.DOOR_SPRING), (0, P.DOOR_APEX), (-hw, P.DOOR_SPRING)]
    cuts.append(geo.prism_xz(poly, -P.WALL_T / 2 - 1, P.WALL_T / 2 + 1))
    ch = P.DOOR_CHANNEL / 2
    cuts.append(geo.box(-hw, hw, -ch, ch, P.DOOR_SPRING, P.DOOR_APEX + 1))
    gw = P.DOOR_GROOVE_W / 2
    cuts.append(geo.box(-hw, hw, -gw, gw, P.DOOR_GROOVE_FLOOR, P.DOOR_CUT_BOTTOM))
    return _clean(body, cuts)


def door_single_base():
    """2in wall: one 1in door bay + 1in pier, centre floor magnet + threshold groove."""
    body = geo.wall_body(P.TILE)
    cuts = geo.magnet_cutters(P.TILE, P.WALL_T)
    dc = -P.DOOR_SINGLE_LEN / 2
    hw = P.DOOR_SINGLE_W / 2
    spring = P.DOOR_APEX - hw
    poly = [(dc - hw, P.DOOR_CUT_BOTTOM), (dc + hw, P.DOOR_CUT_BOTTOM),
            (dc + hw, spring), (dc, P.DOOR_APEX), (dc - hw, spring)]
    cuts.append(geo.prism_xz(poly, -P.WALL_T / 2 - 1, P.WALL_T / 2 + 1))
    ch = P.DOOR_CHANNEL / 2
    cuts.append(geo.box(dc - hw, dc + hw, -ch, ch, spring, P.DOOR_APEX + 1))
    gw = P.DOOR_GROOVE_W / 2
    cuts.append(geo.box(dc - hw, dc + hw, -gw, gw, P.DOOR_GROOVE_FLOOR, P.DOOR_CUT_BOTTOM))
    return _clean(body, cuts)


def window_square_base():
    """2in wall with a square-ish window opening (16 wide x 16 tall)."""
    body = geo.wall_body()
    cuts = geo.magnet_cutters(P.TILE, P.WALL_T)
    cuts.append(geo.box(-8, 8, -P.WALL_T / 2 - 1, P.WALL_T / 2 + 1, 11, 27))
    return _clean(body, cuts)


def fireplace_base():
    """2in hearth: gabled firebox + mantel (no ashlar/logs)."""
    base = geo.box(-25.4, 25.4, -8, 8, 0, 6)
    upright = geo.box(-25.4, 25.4, -8, 8, 6, 30.4)
    cap = geo.frustum(50.8, 16, 30.4, 49.8, 15, 31.4)
    body = union([base, upright, cap], engine="manifold")
    cuts = geo.magnet_cutters(P.TILE, 16, edges=("+x", "-x"))
    poly = [(-12, 6), (12, 6), (12, 12), (0, 24), (-12, 12)]
    cuts.append(geo.prism_xz(poly, 2, 9))
    body = _clean(body, cuts)
    mantel = geo.box(-23, 23, 8, 12, 24.5, 26.5)
    return union([body, mantel], engine="manifold")


# --------------------------------------------------------------- raised set
def dais_base():
    """Plain 2x2 raised platform with a 45 deg edge (sits on a floor)."""
    h = P.DAIS_H
    body = geo.box(-P.TILE / 2, P.TILE / 2, -P.TILE / 2, P.TILE / 2,
                   0, h - P.DAIS_CHAMFER + 0.01)
    cap = geo.frustum(P.TILE, P.TILE, h - P.DAIS_CHAMFER,
                      P.TILE - 2 * P.DAIS_CHAMFER, P.TILE - 2 * P.DAIS_CHAMFER, h)
    return union([body, cap], engine="manifold")


# --------------------------------------------------- modular raised platform
def _platform_tile(edges):
    """Plain 50.8 square platform tile; magnets only on the named edges."""
    t = P.TILE
    body = geo.box(-t / 2, t / 2, -t / 2, t / 2, 0, P.PLATFORM_H)
    return _clean(body, geo.magnet_cutters(t, t, edges=edges))


def platform_base():
    """Interior raised-platform floor: four edge magnets, plain 12.7 top."""
    return _platform_tile(("+x", "-x", "+y", "-y"))


def platform_corner_round_base():
    """Round perimeter corner: square with a filleted +X/+Y outer corner.

    The fillet keeps the two outer sides straight so this tile retains the same
    four edge magnets as every other platform tile. Four of these at 2x2 make a
    rounded square (a squircle); at 3x3+ the straight edge tiles keep the same
    corner radius. That is the intended 'idea of a circle', not a perfect circle.
    """
    t, r = P.TILE, P.PLATFORM_ROUND_R
    square = shp_box(-t / 2, -t / 2, t / 2, t / 2)
    corner = shp_box(t / 2 - r, t / 2 - r, t / 2, t / 2)
    fillet = corner.difference(
        Point(t / 2 - r, t / 2 - r).buffer(r, resolution=64))
    shape = square.difference(fillet)
    body = trimesh.creation.extrude_polygon(shape, height=P.PLATFORM_H)
    return _clean(body, geo.magnet_cutters(t, t))


def stair_base():
    """Plain solid straight stair (six steps, one storey)."""
    return geo.stair()
