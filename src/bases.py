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
import trimesh
from shapely.geometry import Polygon
from trimesh.boolean import union, difference

import params as P
import geo


def _clean(body, cuts):
    return difference([body, union(cuts, engine="manifold")], engine="manifold")


# ------------------------------------------------------------------- floors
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
    rib = geo.prism_x(
        geo.trapezoid(P.DT_BOTTOM, P.DT_MOUTH, P.DT_DEPTH, P.DT_CY,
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
    return _clean(body, [geo.wall_surface_groove(length)])


def wall_base_name(length):
    """The base_swall_<n>x1 key for a wall surface length (derived, R8.1).

    A styled wall surface never names its base: the connector is fixed by its
    as-built length (one socket per inch of edge), so 1/2/3/4 in -> 1x1..4x1.
    """
    n = int(round(length / P.GRID))
    if abs(length - n * P.GRID) > 0.2:
        raise ValueError(f"no base_swall for a {length:.2f} mm wall")
    return f"base_swall_{n}x1"


# A corner is not a base: two straight walls meet at 90 degrees on the grid
# (one 2 in base butts its end face against the other's side face).


# -------------------------------------------------------------------- doors
# A doorway is a WALL: its connector is base_swall_2x1 (flex sockets on the
# floor-facing edge + dovetail rib), and `geo.door_jamb` /
# `geo.door_single_jamb` are the surfaces that slide onto it. There is no
# separate door base: a base is a 6 mm connector frame, so a full-height door
# body cannot live in one (docs/OPENFORGE-SPEC.md, "a wall cannot carry a
# socket").
#
# The same holds for a window: `geo.window_square` is a wall surface on
# base_swall_2x1, so there is no base_window_square either.


# The hearth is a WALL: `geo.fireplace` is a wall surface on base_swall_2x1, so
# there is no base_fireplace (a base is a 6 mm connector frame, docs/BASES.md).


# --------------------------------------------------------------- raised set
def dais_base():
    """6 mm connector base for the raised dais (a raised FLOOR replacement).

    The dais is not stacked on a floor tile: it replaces one, so it mates to
    the surrounding grid with the same four-edge flex sockets as base_floor.
    The dais surface's 5 mm floor-level foot closes the sockets.
    """
    return geo.base_frame((P.TILE, P.TILE))


# --------------------------------------------------- modular raised platform
def _platform_tile(edges):
    """Plain 50.8 square 6 mm connector base; sockets on the named edges."""
    t = P.TILE
    return geo.base_frame((t, t), edges)


def _sockets_for(shape, size, edges=("+x", "-x", "+y", "-y")):
    """One flex socket per inch segment that is still straight on `shape`."""
    cuts = []
    for edge in edges:
        along_x = edge in ("+y", "-y")
        span = size[0] if along_x else size[1]
        n = int(round(span / P.SOCKET_PITCH))
        for k in range(n):
            u = -span / 2 + P.SOCKET_PITCH * (k + 0.5)
            if geo.socket_inside(shape, edge, u, size):
                cuts += geo.socket_at(size, edge, u)
    return cuts


def platform_base():
    """Connector base for the raised platform: four edges, eight flex sockets.

    Deliberately the same connector as base_floor (the platform is a raised
    floor replacement, so it must mate at z=3); the raised body is the
    `platform` surface that sits on this base.
    """
    return _platform_tile(("+x", "-x", "+y", "-y"))


def platform_corner_round_base():
    """Round-corner connector base: filleted outer corner, sockets derived.

    The R=25.4 fillet consumes the two inch segments nearest the corner, so the
    sockets are placed only on segments that are still straight (6 of 8): the
    tile keeps a real flex socket on all four edges without cutting into the
    arc (docs/BASES.md). The base is hollow to the measured 13.7 band so the
    surface skirt locates in the well.
    """
    t, r = P.TILE, P.PLATFORM_ROUND_R
    shape = geo.round_corner_shape(t, r)
    body = trimesh.creation.extrude_polygon(shape, height=P.BASE_H)
    cuts = _sockets_for(shape, (t, t))
    hx, hy = t / 2 - P.BASE_BAND, t / 2 - P.BASE_BAND
    cuts.append(geo.box(-hx, hx, -hy, hy, -0.5, P.BASE_H + 0.5))
    return _clean(body, cuts)


def stair_base():
    """Plain solid straight stair (six steps, one storey)."""
    return geo.stair()


# -------------------------------------------------------------------- bridge
# A bridge deck is a FLOOR TILE with kerbs, not a connector piece: it is glued
# to a standard floor base, so the span joins are that base's own flex sockets
# (one per inch of edge, docs/OPENFORGE-SPEC.md) and nothing below the deck
# needs a bore of its own (docs/BASES.md).
def bridge_base_name(width):
    """The standard floor base under a bridge deck of `width` clear walkway.

    One inch of clear deck is one inch of floor base, derived from the as-built
    width (R8.1), never a hand-kept table. The kerbs sit outside the clear deck
    and overhang the base edge by BRIDGE_CURB_W; the next base size up would
    leave a bare connector-frame apron outside the kerbs instead.
    """
    n = int(round(width / P.GRID))
    base = {1: "base_floor_small", 2: "base_floor_half"}.get(n)
    if base is None or abs(width - n * P.GRID) > 0.2:
        raise ValueError(f"no standard floor base for a {width:.2f} mm deck")
    return base


def bridge_deck_width(surface):
    """The clear deck width of a built bridge surface (measured, R8.1/R7.9).

    A section just above the deck holds only the kerbs, piers and wings, so the
    nearest inner face IS the walkway edge: no caller re-types 25.4 or 50.8.
    """
    sec = surface.section(plane_origin=[0.0, 0.0, P.TILE_TOTAL + 0.6],
                          plane_normal=[0.0, 0.0, 1.0])
    return 2 * min(abs(p[1]) for path in sec.discrete for p in path)


def _bridge_curb(length, cy):
    """A 1.6 mm kerb on the deck edge, rising BRIDGE_CURB_H above the deck.

    It stands on the base top (z=BASE_H) so it unions solidly with the deck
    plate; its top sits 2.6 mm above the finished floor plane. `cy` is the
    kerb centreline, outside the clear deck.
    """
    z0 = P.BASE_H
    top = P.TILE_TOTAL + P.BRIDGE_CURB_H
    zc = top - P.BRIDGE_CHAMFER
    cw, ch = P.BRIDGE_CURB_W, P.BRIDGE_CHAMFER
    lower = geo.box(-length / 2, length / 2, cy - cw / 2, cy + cw / 2, z0, zc)
    upper = geo.frustum(length, cw, zc, length, cw - 2 * ch, top, cy=cy)
    return union([lower, upper], engine="manifold")


def _bridge_pier(px, cy):
    """Raised shore pier: a 3 mm-long block on the kerb, 6 mm above the deck."""
    s, h, ch = P.BRIDGE_PIER_LEN, P.BRIDGE_PIER_H, P.BRIDGE_CHAMFER
    cw = P.BRIDGE_CURB_W
    top = P.TILE_TOTAL + h
    lower = geo.box(px - s / 2, px + s / 2, cy - cw / 2, cy + cw / 2,
                    P.BASE_H, top - ch)
    cap = geo.frustum(s, cw, top - ch, s - 2 * ch, cw - 2 * ch, top,
                      cx=px, cy=cy)
    return union([lower, cap], engine="manifold")


def _bridge_wing(length, width, side):
    """Splayed abutment wing at the shore end: a plan triangle off the deck.

    It reaches BRIDGE_WING outside the clear deck, i.e. past the base edge too:
    a bridge deck has nothing below it but the chasm, so the wing is the one
    feature that prints (and hangs) outside the base footprint.
    """
    w, wl = P.BRIDGE_WING, P.BRIDGE_WING_LEN
    y0 = side * width / 2
    poly = Polygon([(-length / 2, y0), (-length / 2, y0 + side * w),
                    (-length / 2 + wl, y0)])
    m = trimesh.creation.extrude_polygon(
        poly, height=P.TILE_TOTAL + P.BRIDGE_CURB_H - P.BASE_H)
    m.apply_translation([0, 0, P.BASE_H])
    return m


def _bridge(width, end=False):
    """One bridge deck SURFACE: a floor plate with kerbs, on a floor base.

    A **middle** is one 5 ft grid cell; an **end** is the same cell with a
    raised pier and a splayed abutment wing at the shore, so two ends alone
    span 2 cells and each middle adds 5 ft. The deck is the CLEAR width (25.4
    or 50.8 mm) and its top is the finished floor plane (TILE_TOTAL), so it is
    flush with a neighbouring floor tile; the kerbs sit outside the clear deck
    and rise BRIDGE_CURB_H above it.
    """
    L = P.BRIDGE_LEN
    cw = P.BRIDGE_CURB_W
    body = geo.box(-L / 2, L / 2, -width / 2, width / 2, P.BASE_H, P.TILE_TOTAL)
    parts = [body]
    cy = width / 2 + cw / 2
    for s in (1, -1):
        parts.append(_bridge_curb(L, s * cy))
    if end:
        px = -L / 2 + P.BRIDGE_PIER_LEN / 2   # shore face flush with the end
        for s in (1, -1):
            parts.append(_bridge_pier(px, s * cy))
            parts.append(_bridge_wing(L, width, s))
    return union(parts, engine="manifold")


def bridge_mid_5():
    """5 ft wide x 5 ft long bridge deck (one grid span, plain repeat)."""
    return _bridge(P.BRIDGE_W5, end=False)


def bridge_mid_10():
    """10 ft wide x 5 ft long bridge deck (one grid span, plain repeat)."""
    return _bridge(P.BRIDGE_W10, end=False)


def bridge_end_5():
    """5 ft wide bridge end: one grid cell with the shore pier + wings."""
    return _bridge(P.BRIDGE_W5, end=True)


def bridge_end_10():
    """10 ft wide bridge end: one grid cell with the shore pier + wings."""
    return _bridge(P.BRIDGE_W10, end=True)
