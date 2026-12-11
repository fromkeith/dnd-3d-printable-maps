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
from shapely.geometry import Point, Polygon, box as shp_box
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
def _floor_slab(sx, sy, long_edge_spacing=None):
    """Flat 6 mm floor slab with OpenForge magnet pockets on every edge.

    `long_edge_spacing` adds extra pockets at +/-spacing on the +/-Y edges so a
    50.8 mm edge mates with either one 2x2 tile or two 1x1 tiles as well.
    """
    body = geo.box(-sx / 2, sx / 2, -sy / 2, sy / 2, 0, P.BASE_H)
    cuts = geo.magnet_cutters(sx, sy, edges=("+x", "-x"))
    if long_edge_spacing:
        cuts += geo.magnet_cutters(sx, sy, edges=("+y", "-y"),
                                   spacing=long_edge_spacing)
    else:
        cuts += geo.magnet_cutters(sx, sy, edges=("+y", "-y"))
    return _clean(body, cuts)


def floor_base():
    """2x2 floor base on the OpenForge flex spec (docs/OPENFORGE-SPEC.md)."""
    return geo.base_frame((P.TILE, P.TILE))


def floor_half_base():
    """2x1 floor base (50.8 x 25.4): one socket per inch of edge."""
    return geo.base_frame((P.TILE, P.GRID), hollow=False)


def floor_small_base():
    """1x1 floor base (25.4 x 25.4): four sockets, one per edge."""
    return geo.base_frame((P.GRID, P.GRID), hollow=False)


# -------------------------------------------------------------------- walls
def _prism_x(profile_yz, x0, x1):
    """Prism from a (y, z) profile extruded along X (convex profiles only)."""
    pts = [(x0, y, z) for (y, z) in profile_yz] + [(x1, y, z) for (y, z) in profile_yz]
    return trimesh.convex.convex_hull(np.array(pts, float))


def _trapezoid(top, bot, depth, cy, z_top):
    return [(cy - top / 2, z_top), (cy + top / 2, z_top),
            (cy + bot / 2, z_top - depth), (cy - bot / 2, z_top - depth)]


def separate_wall_base(length=P.TILE):
    """Base for a SEPARATE wall: half-inch deep, sockets on the floor edge only.

    The locating joint is INVERTED (rib on the base, groove in the wall): a rib
    standing on the solid top face is attached along its whole length, so
    nothing is left as a thin wall against the outer face. The wall covers this
    base's whole top face, so its face is flush with the floor edge and the
    magnets are trapped. See docs/OPENFORGE-SPEC.md.
    """
    d = P.WALL_BASE_D
    body = geo.box(-length / 2, length / 2, -d / 2, d / 2, 0, P.BASE_H)
    rib = _prism_x(
        _trapezoid(P.DT_BOTTOM, P.DT_MOUTH, P.DT_DEPTH, P.DT_CY,
                   P.BASE_H + P.DT_DEPTH),
        -length / 2 + P.DT_STOP, length / 2 - 0.4)
    body = union([body, rib], engine="manifold")
    cuts = geo.flex_sockets((length, d), edges=("-y",))
    return _clean(body, cuts)


def separate_wall(length=P.TILE, height=P.WALL_SURFACE_H):
    """The wall itself: slides onto a wall_base over the rib.

    Its foot carries the matching groove, so the wall can't lift (the rib is
    wider at the top than at its root) and can't shift sideways. Top lands
    level with a finished floor tile (TILE_TOTAL + WALL_H).
    """
    d = P.WALL_BASE_D
    body = geo.box(-length / 2, length / 2, -d / 2, d / 2, P.BASE_H, P.BASE_H + height)
    groove = _prism_x(
        _trapezoid(P.DT_BOTTOM + 2 * P.DT_CLEAR, P.DT_MOUTH + 2 * P.DT_CLEAR,
                   P.DT_DEPTH + 0.2, P.DT_CY, P.BASE_H + P.DT_DEPTH + 0.2),
        -length / 2 + P.DT_STOP + 0.2, length / 2 + 0.5)   # OPEN at +X so it can slide on
    return _clean(body, [groove])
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


# -------------------------------------------------------------------- bridge
def _bridge_curb(length, cy):
    """A full-height 1.6 mm side wall with a raised lip, running along X.

    It runs from the bed (z=0) so it unions solidly with the deck; its top sits
    2.6 mm above the 6 mm deck. `cy` is the wall centreline.
    """
    z0 = P.BASE_H
    zc = z0 + P.BRIDGE_CURB_H - P.BRIDGE_CHAMFER
    cw, ch = P.BRIDGE_CURB_W, P.BRIDGE_CHAMFER
    lower = geo.box(-length / 2, length / 2, cy - cw / 2, cy + cw / 2, 0, zc)
    upper = geo.frustum(length, cw, zc, length, cw - 2 * ch,
                        z0 + P.BRIDGE_CURB_H, cy=cy)
    return union([lower, upper], engine="manifold")


def _bridge_pier(px, cy):
    """Raised shore pier: a 3 mm-long, full-height block on the side wall."""
    s, h, ch = P.BRIDGE_PIER_LEN, P.BRIDGE_PIER_H, P.BRIDGE_CHAMFER
    cw = P.BRIDGE_CURB_W
    z0 = P.BASE_H
    lower = geo.box(px - s / 2, px + s / 2, cy - cw / 2, cy + cw / 2,
                    0, z0 + h - ch)
    cap = geo.frustum(s, cw, z0 + h - ch, s - 2 * ch, cw - 2 * ch, z0 + h,
                      cx=px, cy=cy)
    return union([lower, cap], engine="manifold")


def _bridge_wing(length, width, side):
    """Splayed abutment wing at the shore end: a full-height plan triangle."""
    w, wl = P.BRIDGE_WING, P.BRIDGE_WING_LEN
    y0 = side * width / 2
    poly = Polygon([(-length / 2, y0), (-length / 2, y0 + side * w),
                    (-length / 2 + wl, y0)])
    return trimesh.creation.extrude_polygon(
        poly, height=P.BASE_H + P.BRIDGE_CURB_H)


def _bridge(width, end=False):
    """One bridge piece: flat 6 mm deck between full-height side walls.

    A **middle** is a 5 ft span; an **end** is a 2.5 ft abutment (two ends make a
    5 ft bridge, and each middle adds 5 ft). The deck is the CLEAR width (25.4 or
    50.8 mm); the walls sit outside it, so the footprint is wider than the
    nominal width. Deck top is 6 mm, flush with a floor tile.
    """
    L = P.BRIDGE_END_LEN if end else P.BRIDGE_LEN
    cw = P.BRIDGE_CURB_W
    body = geo.box(-L / 2, L / 2, -width / 2, width / 2, 0, P.BASE_H)
    parts = [body]
    cy = width / 2 + cw / 2
    for s in (1, -1):
        parts.append(_bridge_curb(L, s * cy))
    if end:
        px = -L / 2 + P.BRIDGE_PIER_LEN / 2   # shore face flush with the end
        for s in (1, -1):
            parts.append(_bridge_pier(px, s * cy))
            parts.append(_bridge_wing(L, width, s))
    body = union(parts, engine="manifold")

    # 50.8 mm span ends get a row of three pockets, so they mate with a 10 ft
    # tile, a 2x1 tile, or two 5 ft tiles. 25.4 mm ends keep one centre pocket.
    spacing = P.GRID / 2 if width > P.GRID + 1e-9 else None
    return _clean(body, geo.magnet_cutters(
        L, width, edges=("+x", "-x"), spacing=spacing))


def bridge_mid_5_base():
    """5 ft wide x 5 ft long bridge middle (one magnet per span end)."""
    return _bridge(P.BRIDGE_W5, end=False)


def bridge_mid_10_base():
    """10 ft wide x 5 ft long bridge middle (three magnets per span end)."""
    return _bridge(P.BRIDGE_W10, end=False)


def bridge_end_5_base():
    """5 ft wide bridge end: one span magnet join + two shore posts."""
    return _bridge(P.BRIDGE_W5, end=True)


def bridge_end_10_base():
    """10 ft wide bridge end: three span magnets + two shore posts."""
    return _bridge(P.BRIDGE_W10, end=True)
