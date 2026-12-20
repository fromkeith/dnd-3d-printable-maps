"""Design invariants for the D&D 3D-printable map tile kit. Run at the end of every build.

Every user-approved feature gets one check the same turn it is approved (R7.3).
Never weaken a check without sign-off; a failing check means the geometry
regressed. These are unit tests for geometry, not renders.
"""
import json
import os
import sys

import numpy as np

import params as P
import geo
import materials
import bases as baselib
from stlpaths import webpath

_results = []

def _wall_locate_gates(name, m):
    """The glue-alignment pockets every wall surface carries (SPEC v2).

    Two blind round divots cut up from the foot's bottom face (`BASE_H`), where
    the locating bosses on base_swall_<length> drop in: void at the pocket,
    solid above its blind ceiling, and solid just outside its wall.
    """
    xs = geo.wall_locate_xs(m.extents[0])
    zmid = P.BASE_H + P.WALL_LOCATE_POCKET_DEPTH * 0.5
    r = P.WALL_LOCATE_POCKET_D / 2
    void = all(not solid_at(m, [x, P.WALL_LOCATE_CY, zmid]) for x in xs)
    blind = all(solid_at(m, [x, P.WALL_LOCATE_CY,
                             P.BASE_H + P.WALL_LOCATE_POCKET_DEPTH + 0.4])
                for x in xs)
    walled = all(solid_at(m, [x + r + 0.3, P.WALL_LOCATE_CY, zmid])
                 for x in xs)
    check(f"{name} has two blind locating pockets in its foot",
          void and blind and walled
          and abs(m.bounds[0][2] - P.BASE_H) <= 0.05,
          f"foot {m.bounds[0][2]:.2f}, d{P.WALL_LOCATE_POCKET_D:.1f} x "
          f"{P.WALL_LOCATE_POCKET_DEPTH:.1f} deep at x={xs[0]:.1f},{xs[1]:.1f}")


def _wall_fit_gate(name, m, base):
    """Glue-joint fit, as built (R2.2/R2.4/R3.1/R2.10): the wall seats on the
    base top with no dig, drops straight down over the bosses, and the pockets
    really locate it (a shifted wall digs into a boss)."""
    clash = geo.intersection([base, m], engine="manifold")
    vol = 0.0 if clash is None else float(clash.volume)
    check(f"{name} seats on its base with no dig (R2.2/R2.4)",
          vol <= 1e-4, f"{vol:.4f} mm3")
    worst = 0.0
    for drop in (0.5, 1.0, 1.5):
        moved = m.copy()
        moved.apply_translation([0.0, 0.0, drop])
        c = geo.intersection([base, moved], engine="manifold")
        worst = max(worst, 0.0 if c is None else float(c.volume))
    check(f"{name} drops straight onto its base (R3.1/R2.3)",
          worst <= 1e-4, f"worst dig {worst:.4f} mm3 over 3 drop poses")
    shifted = m.copy()
    shift = P.WALL_LOCATE_CLEAR + 0.15
    shifted.apply_translation([shift, 0.0, 0.0])
    c = geo.intersection([base, shifted], engine="manifold")
    off = 0.0 if c is None else float(c.volume)
    check(f"{name} pockets locate the wall (a shift digs, R2.10)",
          off > 1e-3, f"{shift:.2f} mm shift -> {off:.2f} mm3")


def check(name, ok, detail=""):
    _results.append((name, bool(ok), detail))
    print(f"  {'ok ' if ok else 'X  '}{name}" + (f"  ({detail})" if detail else ""))
    return bool(ok)


def finish():
    fails = [n for n, ok, _ in _results if not ok]
    print(f"\n{len(_results) - len(fails)}/{len(_results)} invariants hold")
    if fails:
        print("REGRESSED: " + ", ".join(fails))
        sys.exit(1)


def pocket_open(mesh, start, direction, length, n=40):
    """True if a probe from `start` along `direction` never hits solid."""
    d = np.asarray(direction, float)
    d /= np.linalg.norm(d)
    pts = np.asarray(start, float) + np.outer(np.linspace(0, length, n), d)
    return not mesh.contains(pts).any()


def solid_at(mesh, point):
    return bool(mesh.contains([point])[0])


def bed_box(mesh):
    """XY bbox of the bed footprint (bottom 2 mm), ignoring everything above."""
    v = np.asarray(mesh.vertices)
    b = v[v[:, 2] <= 2.0]
    return b.min(axis=0), b.max(axis=0)


def top_z(mesh, x, y, z=20.0):
    """Highest solid surface under (x, y): cast a ray down from above."""
    loc, _, _ = mesh.ray.intersects_location(
        np.array([[float(x), float(y), float(z)]]),
        np.array([[0.0, 0.0, -1.0]]), multiple_hits=True)
    return float(loc[:, 2].max()) if len(loc) else float("nan")


def surface_height_ok(part, declared, ref_z):
    """A surface's declared height, measured from an explicit REFERENCE PLANE.

    Floor surfaces declare their plate thickness above the base top
    (`ref_z = BASE_H`). Raised floors (platform, dais) declare the rise they
    add to a walkable floor, so their reference is the FINISHED FLOOR plane
    (`ref_z = TILE_TOTAL`). Making the datum explicit means neither family can
    be measured from the wrong face: the gate reads the as-built top (R7.12).
    """
    return abs(part.bounds[1][2] - (ref_z + declared)) <= 0.05


def _socket_stats(m, z=None):
    """Count and mean plan area of the flex sockets in a horizontal section.

    A socket is 32.14 mm2 at mid-height; the hollowed centre (>100 mm2) is
    excluded by the area window.
    """
    from shapely.geometry import Polygon
    z = P.BASE_H / 2 if z is None else z
    try:
        sec = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    except Exception:
        return 0, 0.0
    if sec is None:
        return 0, 0.0
    holes = []
    for path in sec.discrete:
        try:
            a = abs(Polygon(path).area)
        except Exception:
            continue
        if 20.0 < a < 45.0:
            holes.append(a)
    return len(holes), (sum(holes) / len(holes) if holes else 0.0)


# ---- FROZEN SPEC (docs/OPENFORGE-SPEC.md) --------------------------------
# Each table is the RECORDED standard for one SPEC_VERSION: the gate compares
# params to these literals and fails on any drift. A deliberate change to the
# connector or envelope is a spec bump -- bump P.SPEC_VERSION and add a new
# table -- never a silent edit. Keep this table and docs/OPENFORGE-SPEC.md in
# step (R7.3, R8.1).  SPEC v1 (the old slide-on dovetail) is retired and
# removed: no dovetail base or legacy DT_* parameter exists in the codebase.
SPEC_FROZEN = {
    # v2 replaces the undercut slide-on dovetail with the glued drop-on
    # locating bosses: no undercut, no slide, no tunnel, bulk-print friendly.
    "v2": {
        "SOCKET_W": 6.0,
        "SOCKET_DEPTH": 6.0,
        "SOCKET_ROUND": 3.0,
        "SOCKET_WALL": 1.0,
        "SOCKET_FLOOR": 1.0,
        "SOCKET_PITCH": 25.4,
        "SOCKET_WIN_W": 1.8,
        "SOCKET_WIN_L": 3.9,
        "BASE_BAND": 13.7,
        "WALL_LOCATE_D": 3.0,        # aligning boss diameter on the wall base
        "WALL_LOCATE_H": 1.0,        # boss height above the base top
        "WALL_LOCATE_CY": 3.4,       # boss centre toward the wall face
        "WALL_LOCATE_INSET": 5.0,    # boss centre from each wall end
        "WALL_LOCATE_CLEAR": 0.2,    # radial + depth clearance per side
        "WALL_LOCATE_POCKET_D": 3.4,     # wall pocket diameter
        "WALL_LOCATE_POCKET_DEPTH": 1.2, # blind pocket depth
        "BASE_H": 6.0,          # connector base height
        "TILE": 50.8,           # 2x2 tile footprint
        "WALL_T": 12.7,         # wall thickness / wall-base depth
        "SURFACE_H": 5.0,       # default surface plate height
    },
}


def _check_spec_freeze():
    """Hold every frozen value to the standard recorded for SPEC_VERSION.

    This is the freeze mechanism: the table above is the single recorded
    standard. Editing params without bumping SPEC_VERSION fails here, and
    bumping the version without recording the new numbers fails too.
    """
    table = SPEC_FROZEN.get(P.SPEC_VERSION)
    check(f"SPEC_VERSION {P.SPEC_VERSION!r} has a recorded standard",
          table is not None,
          "recorded: " + ", ".join(sorted(SPEC_FROZEN)))
    if table is None:
        return
    drift = [f"{k}: params={getattr(P, k)!r} frozen={v!r}"
             for k, v in table.items() if getattr(P, k) != v]
    check(f"frozen spec {P.SPEC_VERSION}: all {len(table)} values unchanged",
          not drift,
          "; ".join(drift) if drift
          else "the recorded connector/envelope standard holds")


def _check_bases(bases, parts=None):
    """Gate the unstyled primitives: body, spec envelope, connectors, openings."""
    parts = parts or {}
    for name, m in bases.items():
        check(f"{name} is a watertight volume",
              m.is_watertight and m.is_volume,
              f"watertight={m.is_watertight} vol={m.volume:.0f}mm3")
        check(f"{name} is ONE connected body", m.body_count == 1,
              f"{m.body_count} bodies")

    spec = {
        "base_floor": (P.TILE, P.TILE, P.BASE_H),
        "base_floor_half": (P.TILE, P.GRID, P.BASE_H),
        "base_floor_small": (P.GRID, P.GRID, P.BASE_H),
        "base_floor_4x1": (4 * P.GRID, P.GRID, P.BASE_H),
        # the straight wall base is now the separate frame (the retired
        # one-piece base_wall* envelope moved here): bed + height, as built
        "base_swall_1x1": (P.GRID, P.WALL_BASE_D, P.BASE_H + P.WALL_LOCATE_H),
        "base_swall_2x1": (P.TILE, P.WALL_BASE_D, P.BASE_H + P.WALL_LOCATE_H),
        "base_swall_3x1": (3 * P.GRID, P.WALL_BASE_D, P.BASE_H + P.WALL_LOCATE_H),
        "base_swall_4x1": (4 * P.GRID, P.WALL_BASE_D, P.BASE_H + P.WALL_LOCATE_H),
        "base_stair": (P.TILE, P.TILE, P.BASE_H + P.STAIR_H),
        "base_platform_corner_round": (P.TILE, P.TILE, P.BASE_H),
    }
    for name, (ex, ey, ez) in spec.items():
        m = bases[name]
        lo, hi = bed_box(m)
        check(f"{name} bed {ex:.1f}x{ey:.1f}, height {ez:.1f}",
              abs((hi[0] - lo[0]) - ex) <= 0.15
              and abs((hi[1] - lo[1]) - ey) <= 0.15
              and abs(m.bounds[1][2] - ez) <= 0.15
              and abs(lo[2]) < 1e-3,
              f"{hi[0]-lo[0]:.1f}x{hi[1]-lo[1]:.1f} h{m.bounds[1][2]:.1f}")

    # -- OpenForge flex socket spec (docs/OPENFORGE-SPEC.md) ----------------
    # The socket is the compatibility surface: every floor/wall base must carry
    # it at the measured size, one per inch of edge, or a neighbouring OpenForge
    # tile will not attract.
    for name, sx, sy in (("base_floor", P.TILE, P.TILE),
                         ("base_floor_half", P.TILE, P.GRID),
                         ("base_floor_small", P.GRID, P.GRID),
                         ("base_floor_4x1", 4 * P.GRID, P.GRID)):
        m = bases[name]
        want = int(round(2 * (sx + sy) / P.SOCKET_PITCH))
        got, area = _socket_stats(m)
        check(f"{name} has one socket per inch of perimeter ({want})",
              got == want, f"{got} sockets")
        check(f"{name} socket plan area matches the spec ({P.SOCKET_AREA:.2f} mm2)",
              abs(area - P.SOCKET_AREA) <= 0.8, f"{area:.2f} mm2")
        # the first socket on the +Y edge sits at -(sx/2) + pitch/2, not at x=0
        u = -sx / 2 + P.SOCKET_PITCH / 2
        y_mid = sy / 2 - P.SOCKET_WALL - (P.SOCKET_DEPTH - P.SOCKET_ROUND) / 2
        y_floor = sy / 2 - P.SOCKET_WALL - (P.SOCKET_DEPTH - 1.0)
        check(f"{name} socket is open at the top face",
              not solid_at(m, [u, y_mid, P.BASE_H - 0.15]),
              "top of the pocket must be void")
        check(f"{name} socket floor is {P.SOCKET_FLOOR:.1f} mm thick",
              solid_at(m, [u, y_floor, P.SOCKET_FLOOR / 2]),
              "1 mm of material under the pocket, clear of the push-out window")

    # -- separate wall: base depth, socket, glue-alignment bosses (SPEC v2) ----
    for name, length in (("base_swall_1x1", P.GRID), ("base_swall_2x1", P.TILE),
                         ("base_swall_3x1", 3 * P.GRID), ("base_swall_4x1", 4 * P.GRID)):
        m = bases[name]
        check(f"{name} is a half-inch wall base ({P.WALL_BASE_D} deep)",
              abs(m.extents[1] - P.WALL_BASE_D) <= 0.15, f"{m.extents[1]:.2f} mm")
        want = int(round(length / P.SOCKET_PITCH))
        got, area = _socket_stats(m)
        check(f"{name} has {want} socket(s) on the floor-facing edge",
              got == want, f"{got}")
        check(f"{name} socket plan area matches the spec ({P.SOCKET_AREA:.2f} mm2)",
              abs(area - P.SOCKET_AREA) <= 0.8, f"{area:.2f} mm2")
        # The magnet drops in from the top and the sliding wall surface closes
        # the pocket (the retired one-piece base_wall guarded its bore the same
        # way): open at the top face, 1 mm of floor under it.
        d = P.WALL_BASE_D
        u = -length / 2 + P.SOCKET_PITCH * 0.5
        y_mid = -(d / 2 - P.SOCKET_WALL - (P.SOCKET_DEPTH - P.SOCKET_ROUND) / 2)
        y_floor = -(d / 2 - P.SOCKET_WALL - (P.SOCKET_DEPTH - 1.0))
        check(f"{name} socket is open at the top face",
              not solid_at(m, [u, y_mid, P.BASE_H - 0.15]),
              "top of the pocket must be void")
        check(f"{name} socket floor is {P.SOCKET_FLOOR:.1f} mm thick",
              solid_at(m, [u, y_floor, P.SOCKET_FLOOR / 2]),
              "1 mm of material under the pocket")
        # glued drop-on joint: two low locating bosses stand proud on the top face
        xs = geo.wall_locate_xs(length)
        tops = [top_z(m, x, P.WALL_LOCATE_CY) for x in xs]
        check(f"{name} has two locating bosses "
              f"(d{P.WALL_LOCATE_D:.1f} x {P.WALL_LOCATE_H:.1f}) on the top face",
              all(abs(h - (P.BASE_H + P.WALL_LOCATE_H)) <= 0.05 for h in tops),
              f"top z {min(tops):.2f}..{max(tops):.2f}")
        check(f"{name} locating bosses are clear above (wall drops on)",
              all(not solid_at(m, [x, P.WALL_LOCATE_CY,
                                   P.BASE_H + P.WALL_LOCATE_H + 0.5])
                  for x in xs),
              "no overhang above the boss")
        edge_gap = (P.WALL_BASE_D / 2
                    - (P.WALL_LOCATE_CY + P.WALL_LOCATE_D / 2))
        sock_gap = ((P.WALL_LOCATE_CY - P.WALL_LOCATE_D / 2)
                    - (P.SOCKET_WALL + P.SOCKET_DEPTH - P.WALL_BASE_D / 2))
        check(f"{name} bosses keep >=0.6 mm to the face and socket band (R1.1)",
              edge_gap >= 0.6 and sock_gap >= 0.6,
              f"outer face {edge_gap:.2f} mm, socket band {sock_gap:.2f} mm")

    check("wall locating bosses clear the pockets per side (R2.1/R2.10)",
          P.WALL_LOCATE_CLEAR >= P.CLEAR_MIN
          and P.WALL_LOCATE_POCKET_D - P.WALL_LOCATE_D
          >= 2 * P.WALL_LOCATE_CLEAR - 1e-6
          and P.WALL_LOCATE_POCKET_DEPTH > P.WALL_LOCATE_H,
          f"radial {P.WALL_LOCATE_CLEAR} mm/side, depth "
          f"+{P.WALL_LOCATE_POCKET_DEPTH - P.WALL_LOCATE_H:.2f} mm")

    # -- bridge kit: deck at the floor plane, kerbs, sockets, shore posts ----
    # A deck is a floor tile with kerbs (docs/BASES.md), so the span joins are
    # the standard floor base's flex sockets (one per inch of edge) and the
    # gates read the SURFACE + the derived base, not a retired bridge base.
    bridges = (("bridge_mid_5", P.BRIDGE_W5), ("bridge_mid_10", P.BRIDGE_W10),
               ("bridge_end_5", P.BRIDGE_W5), ("bridge_end_10", P.BRIDGE_W10))
    for name, width in bridges:
        m = parts[name]
        top = top_z(m, 0.0, 0.0)
        check(f"{name} deck surface tops at the finished floor plane "
              f"({P.TILE_TOTAL:.1f})", abs(top - P.TILE_TOTAL) <= 0.05,
              f"top {top:.2f}")
        # the walkway is measured off the as-built kerbs (R7.9): a section just
        # above the deck holds only the kerbs (and the end piers/wings), so the
        # nearest inner face IS the clear width.
        walk = baselib.bridge_deck_width(m)
        check(f"{name} clear walkway is {width:.1f} mm between the kerbs",
              abs(walk - width) <= 0.02
              and not solid_at(m, [0.0, width / 2 - 0.15,
                                   P.TILE_TOTAL + 0.6]),
              f"{walk:.2f} mm, walkway void")
        check(f"{name} kerb rises {P.BRIDGE_CURB_H:.1f} mm above the deck",
              solid_at(m, [0.0, width / 2 + P.BRIDGE_CURB_W / 2,
                           P.TILE_TOTAL + P.BRIDGE_CURB_H - 0.15])
              and not solid_at(m, [0.0, width / 2 - 0.15,
                                  P.TILE_TOTAL + P.BRIDGE_CURB_H - 0.15]),
              "kerb top is solid over the deck edge, not over the walkway")
        if bases is None:
            continue
        b = bases[baselib.bridge_base_name(width)].copy()
        if b.extents[0] > b.extents[1] + 0.01:   # turn 50.8 across the deck
            b.apply_transform(np.array([[0, -1, 0, 0], [1, 0, 0, 0],
                                        [0, 0, 1, 0], [0, 0, 0, 1]], float))
        # R2.2: the deck sits ON its base (coplanar seat adds no volume) and the
        # kerbs are outside the base outline; any dig is a real regression.
        clash = geo.intersection([b, m], engine="manifold")
        vol = 0.0 if clash is None else float(clash.volume)
        check(f"{name} surface and base do not interpenetrate (R2.2)",
              vol <= 1e-6, f"{vol:.3f} mm3")
        check(f"{name} deck is exactly its base's width (sockets stay trapped)",
              abs(m.extents[0] - b.extents[0]) <= 0.02
              and abs(walk - b.extents[1]) <= 0.02,
              f"deck {m.extents[0]:.1f} x {walk:.1f}, base "
              f"{b.extents[0]:.1f} x {b.extents[1]:.1f}")
        # span ends carry the flex sockets at the inch pitch: 1 on a 5 ft deck,
        # 2 at +/-12.7 on a 10 ft deck -- the retired hand-rolled rows.
        us = (0.0,) if width <= P.GRID + 1e-9 else (P.GRID / 2, -P.GRID / 2)
        hx = b.extents[0] / 2 - P.SOCKET_WALL - P.SOCKET_DEPTH / 2
        hx_floor = b.extents[0] / 2 - P.SOCKET_WALL - (P.SOCKET_DEPTH - 1.0)
        for s in (1, -1):
            got = [u for u in us if not solid_at(
                b, [s * hx, u, P.BASE_H - 0.15])]
            check(f"{name} {'+' if s > 0 else '-'}X span end carries "
                  f"{len(us)} socket(s) at the inch pitch",
                  len(got) == len(us)
                  and all(solid_at(b, [s * hx_floor, u, P.SOCKET_FLOOR / 2])
                          for u in us),
                  f"{len(got)} open pocket(s), {P.SOCKET_FLOOR:.1f} mm floor")
    for name, width in (("bridge_end_5", P.BRIDGE_W5),
                        ("bridge_end_10", P.BRIDGE_W10)):
        m = parts[name]
        px = -P.BRIDGE_LEN / 2 + P.BRIDGE_PIER_LEN / 2
        py = width / 2 + P.BRIDGE_CURB_W / 2
        check(f"{name} has two shore piers",
              solid_at(m, [px, py, P.TILE_TOTAL + P.BRIDGE_CURB_H + 0.5])
              and solid_at(m, [px, -py, P.TILE_TOTAL + P.BRIDGE_CURB_H + 0.5])
              and not solid_at(m, [0.0, py, P.TILE_TOTAL + P.BRIDGE_CURB_H + 0.5]),
              "piers rise above the kerb at the shore, not mid-span")
        check(f"{name} has splayed abutment wings",
              solid_at(m, [-P.BRIDGE_LEN / 2 + 1.0,
                           width / 2 + P.BRIDGE_WING * 0.5,
                           P.TILE_TOTAL + 0.6])
              and solid_at(m, [-P.BRIDGE_LEN / 2 + 1.0,
                               -width / 2 - P.BRIDGE_WING * 0.5,
                               P.TILE_TOTAL + 0.6])
              and not solid_at(m, [P.BRIDGE_LEN / 2 - 1.0,
                                   width / 2 + P.BRIDGE_WING * 0.5,
                                   P.TILE_TOTAL + 0.6]),
              "wings at the shore end only, overhanging the base (R1.2)")
    # -- remove the old one-piece / dovetail wall-base family ----------------
    # A wall is a SURFACE on base_swall_<n>x1; no full-height wall base (legacy
    # horizontal bore) and no dovetail base may be registered or exported.
    retired_bases = sorted(
        n for n in bases
        if n.startswith(("base_wall", "base_corner", "base_fireplace",
                         "base_door", "base_window", "base_vault")))
    check("no retired dovetail/full-height wall bases are registered",
          not retired_bases, ", ".join(retired_bases) or "none")
    non_swall_wall_bases = sorted(
        n for n in bases
        if "wall" in n and not n.startswith("base_swall_"))
    check("every wall base is a base_swall_* glued locating-boss frame",
          not non_swall_wall_bases, ", ".join(non_swall_wall_bases) or
          f"{sum(n.startswith('base_swall_') for n in bases)} base_swall frames")

    # -- raised platform set + dais: the one different connector --------------
    # The platform and the dais are raised FLOOR replacements, so they ride
    # `base_floor` itself (the square frame was a duplicate registration -
    # measured identical, same four-edge flex sockets at magnet z=3). Only the
    # round-corner base is a different connector: it is hollow (the surface
    # skirt locates in its well) and its fillet removes two inch segments, so
    # the derived socket set is 6.
    for name, want in (("base_platform_corner_round", 6),):
        m = bases[name]
        got, area = _socket_stats(m)
        check(f"{name} has {want} flex socket(s) on its straight edges",
              got == want, f"{got} sockets")
        check(f"{name} socket plan area matches the spec ({P.SOCKET_AREA:.2f} mm2)",
              abs(area - P.SOCKET_AREA) <= 0.8, f"{area:.2f} mm2")
        u = -P.TILE / 2 + P.SOCKET_PITCH / 2
        y_mid = P.TILE / 2 - P.SOCKET_WALL - (P.SOCKET_DEPTH - P.SOCKET_ROUND) / 2
        check(f"{name} socket is open at the top face (surface closes it)",
              not solid_at(m, [u, y_mid, P.BASE_H - 0.15]))
    t = P.TILE
    cr = bases["base_platform_corner_round"]
    ins = t / 2 - 4.0
    check("platform round corner has a socket on all four edges",
          not solid_at(cr, [ins, -P.GRID / 2, P.MAG_Z])
          and not solid_at(cr, [-ins, P.GRID / 2, P.MAG_Z])
          and not solid_at(cr, [-P.GRID / 2, ins, P.MAG_Z])
          and not solid_at(cr, [P.GRID / 2, -ins, P.MAG_Z]))
    check("platform round corner drops the two sockets the fillet removes",
          solid_at(cr, [t / 2 - 4.0, P.GRID / 2, P.MAG_Z]),
          "no socket in the arc segment (+X,+12.7)")
    check("platform round corner outer corner is a fillet",
          solid_at(cr, [20.0, -20.0, P.MAG_Z])
          and not solid_at(cr, [t / 2 - 0.5, t / 2 - 0.5, P.MAG_Z]))


def _pane_top(mesh, x, y, patch=2.5):
    """Standing height at a pane centre: the highest point in a 5 mm patch.

    A mini stands on the highest thing at that square, so a decorative dimple or
    a weave groove in the middle of a pane is not the floor the player reads.
    """
    vals = [top_z(mesh, x + dx, y + dy)
            for dx in (-patch, 0.0, patch) for dy in (-patch, 0.0, patch)]
    vals = [v for v in vals if np.isfinite(v)]
    return max(vals) if vals else float("nan")


def grid_relief(mesh, edge=P.GRID_SAMPLE_EDGE):
    """Measure the 5-ft division of a floor on the AS-BUILT mesh (R7.15, R7.9).

    One row per interior grid line: sample the surface along the line and
    compare it with the standing height of the panes either side. The line is
    "divided" where it sits `GRID_RELIEF_MIN` below BOTH adjacent panes, so a
    line that only reads on one side of a slab is not a division.

    The grid is derived from the mesh (extent / GRID cells), not from a list; the
    tile perimeter is a boundary too, but it is the part's own edge and seam, so
    only interior lines are sampled.
    """
    ex, ey = float(mesh.extents[0]), float(mesh.extents[1])
    xs, ys = geo.grid_lines(ex, ey)

    def cells(extent, lines):
        b = [-extent / 2.0] + sorted(lines) + [extent / 2.0]
        return [0.5 * (a + c) for a, c in zip(b[:-1], b[1:])]

    cx, cy = cells(ex, xs), cells(ey, ys)
    out = []
    for axis in ("x", "y"):
        lines = xs if axis == "x" else ys
        normals = cx if axis == "x" else cy        # pane centres across the line
        along = cy if axis == "x" else cx          # pane centres along the line
        span = ey if axis == "x" else ex
        for c in lines:
            lo, hi = -span / 2.0 + edge, span / 2.0 - edge
            # an EVEN count keeps every sample off the tile centre / the
            # perpendicular joint, where a ray can graze a shared edge
            n = max(6, int(round((hi - lo) / 5.0)))
            n += n % 2
            j = int(np.searchsorted(normals, c, side="right"))
            near = [normals[i] for i in (j - 1, j) if 0 <= i < len(normals)]
            reliefs = []
            for u in np.linspace(lo, hi, n):
                x, y = (c, u) if axis == "x" else (u, c)
                line_z = top_z(mesh, x, y)
                k = min(int(np.searchsorted(along, u)), len(along) - 1)
                panes = []
                for p in near:
                    px, py = (p, along[k]) if axis == "x" else (along[k], p)
                    panes.append(_pane_top(mesh, px, py))
                panes = [p for p in panes if np.isfinite(p)]
                if panes and np.isfinite(line_z):
                    reliefs.append(min(panes) - line_z)
            if not reliefs:
                continue
            ok = sum(r >= P.GRID_RELIEF_MIN for r in reliefs)
            out.append({"axis": axis, "coord": float(c), "ok": ok,
                        "n": len(reliefs), "frac": ok / len(reliefs),
                        "min": float(np.min(reliefs)),
                        "med": float(np.median(reliefs)),
                        "max": float(np.max(reliefs))})
    return out


def _check_floor_grid(parts):
    """The 5-ft grid must read on every floor tile's top (R7.15).

    Scoped by naming convention, never a hand-kept list: every `floor_*` tile
    and every plain `template_floor_*` top is walkable, so a new floor (styled,
    template or nature) is gated the moment it builds. Raised floors (dais,
    platform) are a different family and are not floor tiles.
    """
    names = sorted(n for n in parts
                   if n.startswith("floor_") or n.startswith("template_floor_"))
    for name in names:
        lines = grid_relief(parts[name])
        ok = all(ln["frac"] >= P.GRID_PASS_SHARE for ln in lines)
        detail = "; ".join(
            f"{ln['axis']}={ln['coord']:+.1f}: {ln['min']:.2f}..{ln['max']:.2f} mm, "
            f"{ln['ok']}/{ln['n']} points" for ln in lines)
        check(f"{name} divides the 5-ft grid along every interior line (R7.15)",
              ok, detail or "1x1: the tile edges are the grid boundary")


def run_checks(parts, bases=None, wall_surfaces=()):
    # the spec freeze comes first: a drifted standard invalidates every fit.
    _check_spec_freeze()
    for name, m in parts.items():
        check(f"{name} is a watertight volume",
              m.is_watertight and m.is_volume,
              f"watertight={m.is_watertight} vol={m.volume:.0f}mm3")
        bc = m.body_count
        check(f"{name} is ONE connected body (no floating geometry)",
              bc == 1, f"{bc} bodies")

    # -- two-part floors: a styled SURFACE on base_floor --------------------
    # (docs/OPENFORGE-SPEC.md: a tile is a 6 mm connector base + a surface.
    # The 50.8 footprint and the flex sockets are gated on base_floor below.)
    fp = parts["floor_plain"]
    rim = P.TILE - 2 * P.LOCATE_CLEAR
    check("floor plain surface is 50.8 minus 2*LOCATE_CLEAR (sits on its base)",
          np.allclose(fp.extents[:2], [rim, rim], atol=0.02), f"{fp.extents[:2]}")
    check("floor plain surface top is its declared height",
          abs((fp.bounds[1][2] - P.BASE_H) - P.FLOOR_PLAIN_H) <= 0.05,
          f"{fp.bounds[1][2] - P.BASE_H:.2f} mm above the base")

    # -- floor wear: settled stones, not milled rectangles (R1.1/R1.13) ------
    TOP = P.BASE_H + P.FLOOR_PLAIN_H
    cells = geo.flagstone_cells()
    centres = [top_z(fp, c.centroid.x, c.centroid.y) for c in cells]
    check("floor wear settles EVERY stone (whole top lowered, not a spot recess)",
          max(centres) <= TOP - 0.05,
          f"stone centres {min(centres):.2f}..{max(centres):.2f}")
    check("floor stones settle to different heights (uneven floor, no uniform cut)",
          max(centres) - min(centres) >= 0.15,
          f"spread {max(centres) - min(centres):.2f} mm")
    hy0, _ = geo.flagstone_long_joints()
    joint_floor = top_z(fp, P.TILE / 8, hy0)          # between two cross-joints
    check("floor surface keeps >=0.6 mm of plate under the mortar groove (R1.1)",
          joint_floor - P.BASE_H >= 0.6,
          f"{joint_floor - P.BASE_H:.2f} mm plate under the joint")
    check("floor wear leaves the rim edge at nominal height (tiles butt flat)",
          min(top_z(fp, s * (P.TILE / 2 - P.LOCATE_CLEAR - 0.05),
                    t * (P.TILE / 2 - P.LOCATE_CLEAR - 0.05))
              for s in (-1, 1) for t in (-1, 1)) >= TOP - 0.05,
          "rim corners")
    check("floor wear max cut <= 1.0 mm (R1.1 printability)",
          P.WEAR_SINK_MIN - P.WEAR_JITTER >= 0.10
          and (P.WEAR_SINK_MAX + P.WEAR_JITTER + P.WEAR_TILT
               + P.WEAR_GRAIN) <= 1.0,
          f"sink {P.WEAR_SINK_MIN}-{P.WEAR_SINK_MAX} + tilt {P.WEAR_TILT} "
          f"+ grain {P.WEAR_GRAIN}")
    # a cross-joint that stops short of the longitudinal joint leaves a
    # sub-0.6 mm bridge (R1.1); probe just inside each interior joint end
    joint_ends = []
    for x, y0, y1 in geo.flagstone_joints():
        for y, edge in ((y0 + 0.8, y0), (y1 - 0.8, y1)):
            if abs(edge) < P.TILE / 2 - 0.5:
                joint_ends.append(top_z(fp, x, y))
    check("floor cross-joints reach the longitudinal joint (no bridge, R1.1)",
          max(joint_ends) <= TOP - 0.5,
          f"highest joint end {max(joint_ends):.2f}")

    # -- every styled floor: declared surface height, skirt, socket band ----
    # The old horizontal O5x3 bore is gone with the one-piece slab: the magnet
    # lives in base_floor's flex socket, and the surface must stay out of that
    # band (it closes the socket mouths from the top only).
    floors = {
        "floor_plain": P.FLOOR_PLAIN_H,
        "floor_cracked": P.FLOOR_CRACKED_H,
        "floor_large": P.FLOOR_LARGE_H,
        "floor_mosaic": P.FLOOR_MOSAIC_H,
        "floor_grate": P.FLOOR_GRATE_H,
        "floor_rock": P.FLOOR_ROCK_H,
        "floor_carpet": P.FLOOR_CARPET_H,
        # nature ground cover: same pairing, its own declared height
        "floor_dirt": P.NATURE_DIRT_H,
        "floor_moss": P.NATURE_MOSS_H,
        "floor_maple": P.NATURE_MAPLE_H,
        "floor_gravel": P.NATURE_GRAVEL_H,
        # nature2 ground cover (art-first woodland set)
        "floor_litter": P.NATURE2_LITTER_H,
        "floor_bedrock": P.NATURE2_BEDROCK_H,
        "floor_grass": P.NATURE2_GRASS_H,
        "floor_earth": P.NATURE2_EARTH_H,
        "floor_meadow": P.NATURE2_MEADOW_H,
    }
    well = P.TILE - 2 * P.BASE_BAND
    band_probes = ((20.0, 0.0), (-20.0, 0.0), (0.0, 20.0), (0.0, -20.0))
    for name, h in floors.items():
        m = parts[name]
        check(f"{name} surface height is its declared {h:.1f} mm (R7.12)",
              abs((m.bounds[1][2] - P.BASE_H) - h) <= 0.05,
              f"{m.bounds[1][2] - P.BASE_H:.2f} mm above the base")
        check(f"{name} surface rim is {rim:.2f} mm (LOCATE_CLEAR inset)",
              np.allclose(m.extents[:2], [rim, rim], atol=0.02), f"{m.extents[:2]}")
        check(f"{name} skirt drops {P.FLOOR_SKIRT_H:.1f} mm into the base well",
              abs(m.bounds[0][2] - (P.BASE_H - P.FLOOR_SKIRT_H)) <= 0.05,
              f"z0 {m.bounds[0][2]:.2f}")
        v = np.asarray(m.vertices)
        sk = v[v[:, 2] < P.BASE_H - 0.01]
        skirt = float(sk[:, 0].max() - sk[:, 0].min()) if len(sk) else 0.0
        check(f"{name} skirt locates in the 23.4 well ({P.LOCATE_CLEAR} mm/side)",
              abs(skirt - (well - 2 * P.LOCATE_CLEAR)) <= 0.02,
              f"{skirt:.2f} mm in {well:.2f} mm well")
        check(f"{name} never intrudes on the base socket band",
              not any(solid_at(m, [x, y, P.BASE_H - 0.5]) for x, y in band_probes),
              "surface is void over the 13.7 mm band")
        check(f"{name} rim clears the tile face (two tiles butt, R2.1)",
              (P.TILE - m.extents[0]) / 2 >= P.CLEAR_MIN - 1e-6,
              f"{(P.TILE - m.extents[0]) / 2:.2f} mm/side")
        if bases is not None:
            clash = geo.intersection([bases["base_floor"], m], engine="manifold")
            check(f"{name} does not interpenetrate base_floor (R2.2)",
                  clash.volume <= 1e-3, f"{clash.volume:.3f} mm3")

    # -- R7.15: every floor tile must make the 5-ft grid legible -------------
    _check_floor_grid(parts)

    # -- two-part walls: every styled wall is a SURFACE on base_swall_<n>x1 --
    # (docs/OPENFORGE-SPEC.md: the base carries the locating bosses + flex
    # sockets, so the surface has no bore of its own. It covers the base's top
    # face and its foot lands exactly on BASE_H, so it closes the sockets
    # without entering them and drops straight over the bosses.)
    wall_top = P.TILE_TOTAL + P.WALL_H
    for name in wall_surfaces:
        m = parts[name]
        length = m.extents[0]
        base_key = baselib.wall_base_name(length)
        check(f"{name} is a wall SURFACE on {base_key} (foot on the base top)",
              abs(m.bounds[0][2] - P.BASE_H) <= 0.05,
              f"foot z {m.bounds[0][2]:.3f}")
        if name != "wall_mossy":               # deliberately broken top
            check(f"{name} top is {wall_top:.1f} (wall on a finished floor, R7.12)",
                  abs(m.bounds[1][2] - wall_top) <= 0.15,
                  f"top {m.bounds[1][2]:.2f}")
        v = np.asarray(m.vertices)
        foot = v[v[:, 2] <= P.BASE_H + 0.3]
        fx = float(foot[:, 0].max() - foot[:, 0].min())
        fy = float(foot[:, 1].max() - foot[:, 1].min())
        check(f"{name} foot is {length:.1f} x {P.WALL_T:.1f} on the base",
              abs(fx - length) <= 0.15 and abs(fy - P.WALL_T) <= 0.15,
              f"{fx:.2f} x {fy:.2f}")
        check(f"{name} never intrudes on the base socket band",
              m.bounds[0][2] >= P.BASE_H - 1e-3
              and not solid_at(m, [0.0, -P.WALL_T / 2, P.BASE_H - 0.5]),
              "surface is void below the base top")
        _wall_locate_gates(name, m)
        if bases is not None:
            _wall_fit_gate(name, m, bases[base_key])

    # No one-piece straight wall may creep back in. A corner is not exempt:
    # it is two straight surfaces meeting at 90 degrees (docs/BASES.md).
    straight = [n for n in parts if n.startswith("wall_")]
    check("every straight styled wall is a two-part surface on a base",
          bool(straight)
          and all(parts[n].bounds[0][2] >= P.BASE_H - 0.01 for n in straight),
          f"{len(straight)} walls")

    # -- corner = two straight walls meeting at 90 degrees (no corner piece) --
    # The user replaced the printed L with two straights (R7.3): gate the joint
    # as built, so a layout change cannot silently overlap the arms or open the
    # corner. `geo.corner_arms` is the one layout the demos also use.
    if bases is not None:
        s0 = parts["wall_straight"]
        bp0 = bases[baselib.wall_base_name(s0.extents[0])]
        arms = geo.corner_arms(s0, bp0, -P.WALL_T, -P.WALL_T, 0)
        sv, sh = arms["surface_v"], arms["surface_h"]
        bv, bh = arms["base_v"], arms["base_h"]

        def _v(a, b):
            c = geo.intersection([a, b], engine="manifold")
            return 0.0 if c is None else float(c.volume)

        check("corner arms do not interpenetrate (R2.1/R2.4)",
              _v(sv, sh) <= 1e-6 and _v(bv, bh) <= 1e-6,
              f"surface {_v(sv, sh):.3f}, base {_v(bv, bh):.3f} mm3")
        butt = abs(sh.bounds[0][0] - sv.bounds[1][0])
        ovl = (min(sv.bounds[1][1], sh.bounds[1][1])
               - max(sv.bounds[0][1], sh.bounds[0][1]))
        check("corner arms butt face-to-face, no gap (R2.2)",
              butt <= 0.02 and ovl >= P.WALL_T - 0.1,
              f"{butt:.3f} mm gap, {ovl:.1f} mm shared face")
        bbutt = abs(bh.bounds[0][0] - bv.bounds[1][0])
        bovl = (min(bv.bounds[1][1], bh.bounds[1][1])
                - max(bv.bounds[0][1], bh.bounds[0][1]))
        check("corner arm BASES butt face-to-face (R2.1)",
              bbutt <= 0.02 and bovl >= P.WALL_T - 0.1,
              f"{bbutt:.3f} mm gap, {bovl:.1f} mm shared face")
        lo = np.minimum(sv.bounds[0], sh.bounds[0])
        hi = np.maximum(sv.bounds[1], sh.bounds[1])
        check("corner block is 63.5 x 50.8 as built (R7.12)",
              abs((hi[0] - lo[0]) - (P.TILE + P.WALL_T)) <= 0.15
              and abs((hi[1] - lo[1]) - P.TILE) <= 0.15,
              f"{hi[0]-lo[0]:.1f} x {hi[1]-lo[1]:.1f}")
        zc = P.TILE_TOTAL - 0.5
        check("corner leaves the wrapped floor cell clear (50.8 x 50.8)",
              not solid_at(sv, [1.0, 1.0, zc]) and not solid_at(sh, [1.0, 1.0, zc]),
              "room-side cell is void")
        check("corner inside post is a full wall thickness",
              solid_at(sv, [-1.0, 1.0, zc]) and solid_at(sh, [1.0, -1.0, zc]))
        check("corner arms use two identical straight pieces (no corner print)",
              abs(sv.volume - sh.volume) <= 0.5
              and abs(sv.bounds[0][2] - P.BASE_H) <= 0.02
              and abs(sh.bounds[0][2] - P.BASE_H) <= 0.02,
              f"{sv.volume:.1f} / {sh.volume:.1f} mm3, foot at {sv.bounds[0][2]:.1f}")
        # the surface closes the socket band on each arm (magnets stay trapped)
        cov = all(abs(a.bounds[0][i] - b.bounds[0][i]) <= 0.05
                  and abs(a.bounds[1][i] - b.bounds[1][i]) <= 0.05
                  for a, b in ((sv, bv), (sh, bh)) for i in (0, 1))
        check("corner arm surfaces cover their base sockets (R2.4)", cov,
              "every arm's socket band is closed by its wall")

    # -- magnet pockets: OpenForge bore, open at the face, blind inside ------
    check("magnet bore is the OpenForge spec (5.0 dia x 3.0 deep, R7.12)",
          abs(P.MAG_DIA - 5.0) < 1e-9 and abs(P.MAG_DEPTH - 3.0) < 1e-9,
          f"{P.MAG_DIA:.1f} x {P.MAG_DEPTH:.1f} mm")
    check("reference magnet is in the OpenForge flex family",
          (P.MAGNET_D, P.MAGNET_H) in P.MAG_FAMILY,
          f"{P.MAGNET_D:.1f} x {P.MAGNET_H:.1f} mm")
    check("reference magnet has radial clearance >= 0.1 mm/side (R1.4)",
          (P.MAG_DIA - P.MAGNET_D) / 2 >= P.CLEAR_MIN,
          f"{(P.MAG_DIA - P.MAGNET_D) / 2:.2f} mm")
    check("reference magnet has depth clearance >= 0.1 mm",
          P.MAG_DEPTH - P.MAGNET_H >= P.CLEAR_MIN,
          f"{P.MAG_DEPTH - P.MAGNET_H:.2f} mm")
    # OpenForge spec exception to R1.1's 0.8 mm wall: a 5.0 mm bore in a 6 mm
    # base leaves 0.5 mm of skin. Compatibility is a hard requirement.
    check("magnet bore keeps the OpenForge base skin (>=0.5 mm)",
          (P.BASE_H - P.MAG_DIA) / 2 >= 0.5, f"{(P.BASE_H - P.MAG_DIA) / 2:.2f} mm")

    # -- wall envelope ------------------------------------------------------
    w = parts["wall_straight"]
    check("wall thickness is 12.7",
          abs(w.extents[1] - P.WALL_T) < 0.02, f"{w.extents[1]:.2f}")
    check("wall height is 36.4 (wall surface on a finished floor)",
          abs(w.bounds[1][2] - (P.TILE_TOTAL + P.WALL_H)) < 0.02,
          f"{w.bounds[1][2]:.2f}")

    # -- doorway: open through the jamb, leaf standing on the finished floor --
    wall_top = P.TILE_TOTAL + P.WALL_H

    def _clash(a, b):
        c = geo.intersection([a, b], engine="manifold")
        return 0.0 if c is None else float(c.volume)

    dj = parts["door_jamb"]
    check("door opening pierces the wall",
          pocket_open(dj, [0, -P.WALL_T, P.DOOR_CUT_BOTTOM + 4], [0, 1, 0],
                      2 * P.WALL_T))
    check("door jamb is solid outside the opening",
          solid_at(dj, [P.DOOR_W / 2 + 5, 0, P.DOOR_SPRING + 2]))
    leaf = parts["door_leaf"]
    body_h = (P.DOOR_SPRING - P.DOOR_GROOVE_FLOOR) + (P.DOOR_W / 2 - P.CLEAR)
    opening_h = P.DOOR_APEX - P.DOOR_GROOVE_FLOOR
    check("door leaf body fits inside the opening",
          leaf.extents[0] <= P.DOOR_W - 2 * P.CLEAR + 0.02 and body_h <= opening_h + 0.02,
          f"{leaf.extents[0]:.1f} x {body_h:.1f} body")
    check("door leaf has the grab tab above the wall",
          leaf.extents[1] >= P.DOOR_TAB_TOP - P.DOOR_GROOVE_FLOOR - 0.1,
          f"top {leaf.extents[1]:.1f} mm")
    check("door leaf decorated envelope is as built (R2.9)",
          abs(leaf.extents[2] - (P.DOOR_LEAF_T + P.DOOR_LEAF_DECOR)) <= 0.05,
          f"{leaf.extents[2]:.2f} mm")
    check("door slot clears the decorated leaf with slip (R2.9)",
          P.DOOR_GROOVE_W - leaf.extents[2] >= 2 * P.CLEAR_MIN - 1e-6
          and P.DOOR_CHANNEL - leaf.extents[2] >= 2 * P.CLEAR_MIN - 1e-6,
          f"slot {P.DOOR_GROOVE_W:.1f}, channel {P.DOOR_CHANNEL:.1f}, "
          f"leaf {leaf.extents[2]:.1f}")
    check("door slot leaves >=0.6 mm to the jamb faces (R1.1)",
          P.WALL_T / 2 - P.DOOR_GROOVE_W / 2 >= 0.6,
          f"{P.WALL_T / 2 - P.DOOR_GROOVE_W / 2:.2f} mm")
    check("door sill keeps >=0.6 mm over the base locating boss (R1.1)",
          P.DOOR_GROOVE_FLOOR - (P.BASE_H + P.WALL_LOCATE_H) >= 0.6,
          f"{P.DOOR_GROOVE_FLOOR - (P.BASE_H + P.WALL_LOCATE_H):.2f} mm")
    # as-built seat: the leaf bottom is AT the floor plane, not sunk in the base
    seated = geo.upright_leaf(leaf, 0.0, 0.0, P.DOOR_GROOVE_FLOOR)
    check("door leaf stands on the finished floor plane (R7.9)",
          abs(seated.bounds[0][2] - P.TILE_TOTAL) <= 0.02,
          f"leaf bottom {seated.bounds[0][2]:.2f}, floor {P.TILE_TOTAL:.1f}")
    seat_dig = _clash(dj, seated)
    check("door leaf seats in the slot without touching the jamb (R2.2)",
          seat_dig <= 1e-3, f"{seat_dig:.3f} mm3")
    # R3.1/R2.3: lower the leaf in from above through the open-top channel and
    # check every pose of the insertion path, not just the final seat.
    worst = 0.0
    for k in range(13):
        drop = (wall_top - P.TILE_TOTAL) * (1.0 - k / 12.0)
        moved = seated.copy()
        moved.apply_translation([0, 0, drop])
        worst = max(worst, _clash(dj, moved))
    check("door leaf has a clear insertion path down into the slot (R3.1/R2.3)",
          worst <= 1e-3, f"worst dig {worst:.3f} mm3 over 13 poses")
    # threshold slot: the sill under it is the floor the leaf stands on
    check("door threshold slot is open above the floor plane",
          pocket_open(dj, [0, 0, P.DOOR_GROOVE_FLOOR + 0.2], [0, 0, 1],
                      P.DOOR_CUT_BOTTOM - P.DOOR_GROOVE_FLOOR - 0.2))
    check("door threshold sill is solid under the leaf",
          solid_at(dj, [0, 0, P.DOOR_GROOVE_FLOOR - 0.6]))
    check("door threshold slot side walls are solid",
          solid_at(dj, [0, P.DOOR_GROOVE_W / 2 + 0.35, P.DOOR_GROOVE_FLOOR + 0.5]))
    check("door groove captures the decorated leaf",
          P.DOOR_GROOVE_W - (P.DOOR_LEAF_T + P.DOOR_LEAF_DECOR) >= 2 * P.CLEAR_MIN,
          f"{P.DOOR_GROOVE_W - (P.DOOR_LEAF_T + P.DOOR_LEAF_DECOR):.2f} mm")
    # the slot must be open upward all the way for the DM to lift the leaf out
    check("door slot is open to the top (leaf removable)",
          pocket_open(dj, [0, 0, P.DOOR_SPRING], [0, 0, 1],
                      wall_top - P.DOOR_SPRING + 3))
    check("door shoulder channel is open (leaf path clears the arch plates)",
          pocket_open(dj, [10, 0, 30], [0, 0, 1], 3))
    check("door arch plate is solid at the shoulder",
          solid_at(dj, [10, P.WALL_T / 2 - 2, 30]))
    check("slip clearance policy >= 0.1 mm/side", P.CLEAR >= P.CLEAR_MIN,
          f"{P.CLEAR} mm")
    check("door channel clears the decorated leaf with slip",
          P.DOOR_CHANNEL - (P.DOOR_LEAF_T + P.DOOR_LEAF_DECOR) >= 2 * P.CLEAR_MIN,
          f"{P.DOOR_CHANNEL:.1f} mm slot")
    check("door gable side slip >= 0.1 mm",
          P.CLEAR / np.sqrt(2) >= P.CLEAR_MIN, f"{P.CLEAR / np.sqrt(2):.2f} mm")
    check("vault wheel radial slip >= 0.1 mm", P.VAULT_CLEAR >= P.CLEAR_MIN,
          f"{P.VAULT_CLEAR} mm")
    # single-width door
    sj = parts["door_single_jamb"]
    sl = parts["door_single_leaf"]
    dc = -P.DOOR_SINGLE_LEN / 2
    single_spring = P.DOOR_APEX - P.DOOR_SINGLE_W / 2
    check("single door opening pierces the wall",
          pocket_open(sj, [dc, -P.WALL_T, P.DOOR_CUT_BOTTOM + 2], [0, 1, 0],
                      2 * P.WALL_T))
    check("single door slot is open to the top",
          pocket_open(sj, [dc, 0, single_spring], [0, 0, 1],
                      wall_top - single_spring + 3))
    check("single leaf fits the opening",
          sl.extents[0] <= P.DOOR_SINGLE_W - 2 * P.CLEAR + 0.02,
          f"{sl.extents[0]:.1f} mm")
    single_body_h = ((single_spring - P.DOOR_GROOVE_FLOOR)
                     + (P.DOOR_SINGLE_W / 2 - P.CLEAR))
    single_opening_h = P.DOOR_APEX - P.DOOR_GROOVE_FLOOR
    check("single leaf body fits the opening height",
          single_body_h <= single_opening_h + 0.02, f"{single_body_h:.1f} mm")
    single_seated = geo.upright_leaf(sl, dc, 0.0, P.DOOR_GROOVE_FLOOR)
    check("single leaf stands on the finished floor plane (R7.9)",
          abs(single_seated.bounds[0][2] - P.TILE_TOTAL) <= 0.02,
          f"leaf bottom {single_seated.bounds[0][2]:.2f}")
    single_dig = _clash(sj, single_seated)
    check("single leaf seats in its slot without touching the jamb (R2.2)",
          single_dig <= 1e-3, f"{single_dig:.3f} mm3")
    check("single door threshold slot is open above the floor plane",
          pocket_open(sj, [dc, 0, P.DOOR_GROOVE_FLOOR + 0.2], [0, 0, 1],
                      P.DOOR_CUT_BOTTOM - P.DOOR_GROOVE_FLOOR - 0.2))
    check("single door threshold sill is solid under the leaf",
          solid_at(sj, [dc, 0, P.DOOR_GROOVE_FLOOR - 0.6]))
    check("single door threshold slot side walls are solid",
          solid_at(sj, [dc, P.DOOR_GROOVE_W / 2 + 0.35, P.DOOR_GROOVE_FLOOR + 0.5]))
    check("single door channel clears the decorated leaf",
          P.DOOR_CHANNEL - (P.DOOR_LEAF_T + P.DOOR_LEAF_DECOR) >= 2 * P.CLEAR_MIN)

    # -- plain square window: wall SURFACE, opening exactly as authored ------
    ws = parts["window_square"]
    w0 = P.TILE_TOTAL + P.WINDOW_SQ_SILL
    w1 = w0 + P.WINDOW_SQ_CLEAR
    wm = (w0 + w1) / 2
    check("window_square opening pierces the wall",
          pocket_open(ws, [0, -P.WALL_T, wm], [0, 1, 0], 2 * P.WALL_T))
    check("window_square clear opening is 16 wide (as authored, R7.9)",
          pocket_open(ws, [-P.WINDOW_SQ_CLEAR / 2 + 0.1, 0, wm], [1, 0, 0],
                      P.WINDOW_SQ_CLEAR - 0.2)
          and solid_at(ws, [-P.WINDOW_SQ_CLEAR / 2 - 0.5, 0, wm])
          and solid_at(ws, [P.WINDOW_SQ_CLEAR / 2 + 0.5, 0, wm]),
          f"{P.WINDOW_SQ_CLEAR:.1f} mm")
    sill = top_z(ws, 0.0, 0.0, wm)                 # nearest solid below the void
    head = top_z(ws, 0.0, 0.0, w1 + 1.0)           # nearest solid under the head
    check("window_square sill and head are as built (R7.9/R7.12)",
          abs(sill - w0) <= 0.02 and abs(head - w1) <= 0.02,
          f"sill {sill:.2f} (floor+{sill - P.TILE_TOTAL:.2f}), "
          f"head {head:.2f} (clear {head - sill:.2f})")

    # -- raised floors: platform + dais, measured from the finished floor -----
    # A raised floor replaces a floor tile: its foot is on the connector base
    # (it closes the sockets), but its DECLARED rise is what it adds to a
    # walkable floor, so the height gate takes the floor plane as its datum.
    raised = {"platform": P.PLATFORM_H,
              "platform_corner_round": P.PLATFORM_H,
              "dais": P.DAIS_H}
    for name, rise in raised.items():
        m = parts[name]
        check(f"{name} is a raised-floor SURFACE (rim on the base top)",
              solid_at(m, [P.TILE / 2 - 1.2, 0.0, P.BASE_H + 0.2])
              and not solid_at(m, [P.TILE / 2 - 1.2, 0.0, P.BASE_H - 1.0]),
              "rim face starts at BASE_H; only the skirt goes below")
        check(f"{name} rises {rise:.1f} above the finished floor (R7.12)",
              surface_height_ok(m, rise, P.TILE_TOTAL),
              f"top {m.bounds[1][2]:.2f} = floor {P.TILE_TOTAL:.1f} "
              f"+ {m.bounds[1][2] - P.TILE_TOTAL:.2f}")
        check(f"{name} rim clears the tile face (two tiles butt, R2.1)",
              (P.TILE - m.extents[0]) / 2 >= P.CLEAR_MIN - 1e-6
              and (P.TILE - m.extents[1]) / 2 >= P.CLEAR_MIN - 1e-6,
              f"{m.extents[0]:.2f} x {m.extents[1]:.2f}")
        check(f"{name} skirt drops {P.FLOOR_SKIRT_H:.1f} mm into the base well",
              abs(m.bounds[0][2] - (P.BASE_H - P.FLOOR_SKIRT_H)) <= 0.05,
              f"z0 {m.bounds[0][2]:.2f}")
        check(f"{name} never intrudes on the base socket band",
              not any(solid_at(m, [x, y, P.BASE_H - 0.5]) for x, y in band_probes),
              "surface is void over the 13.7 mm band")
        if bases is not None:
            key = ("base_platform_corner_round" if name.endswith("round")
                   else "base_floor")
            clash = geo.intersection([bases[key], m], engine="manifold")
            check(f"{name} does not interpenetrate {key} (R2.2)",
                  clash.volume <= 1e-3, f"{clash.volume:.3f} mm3")
    pc = parts["platform_corner_round"]
    top = P.TILE_TOTAL + P.PLATFORM_H - 0.5
    check("platform_corner_round keeps the filleted corner on the surface",
          solid_at(pc, [0, 0, top])
          and not solid_at(pc, [P.TILE / 2 - 0.5, P.TILE / 2 - 0.5, top]))
    d = parts["dais"]
    dtop = P.TILE_TOTAL + P.DAIS_H
    check("dais token recess is open from the top",
          pocket_open(d, [0, 0, dtop - 0.4], [0, 0, 1], 0.6))
    check("dais recess floor is solid",
          solid_at(d, [0, 0, dtop - P.DAIS_RECESS_D - 0.7]))

    # -- round vault door: a wall SURFACE on base_swall_2x1 ------------------
    vf = parts["vault_frame"]
    zc = P.VAULT_WHEEL_Z
    check("vault bore pierces the frame",
          pocket_open(vf, [0, -P.WALL_T, zc], [0, 1, 0], 2 * P.WALL_T))
    check("vault back lip is solid (retains the wheel)",
          solid_at(vf, [(P.VAULT_LIP + P.VAULT_BORE) / 4, -5.0, zc]))
    check("vault frame is solid outside the bore",
          solid_at(vf, [P.VAULT_BORE / 2 + 3, 0, zc]))
    groove_top = P.BASE_H + P.WALL_LOCATE_POCKET_DEPTH
    check("vault bore clears the wall-surface foot locating pockets (R1.1)",
          (zc - P.VAULT_BORE / 2) - groove_top >= P.CLEAR_MIN,
          f"{(zc - P.VAULT_BORE / 2) - groove_top:.2f} mm of material")
    check("vault lintel above the bore is as authored (2.4 mm)",
          abs((wall_top - (zc + P.VAULT_BORE / 2)) - 2.4) <= 0.05,
          f"{wall_top - (zc + P.VAULT_BORE / 2):.2f} mm")
    w = parts["vault_wheel"]
    check("wheel diameter fits the bore with running clearance",
          abs(w.extents[0] - (P.VAULT_BORE - 2 * P.VAULT_CLEAR)) < 0.05,
          f"{w.extents[0]:.2f} mm")
    check("wheel disc fits the bore depth under the lip (R2.7)",
          P.VAULT_DISC_T <= P.WALL_T - P.VAULT_LIP_D,
          f"{P.VAULT_DISC_T:.1f} <= {P.WALL_T - P.VAULT_LIP_D:.1f} mm")
    check("wheel bottom clears the foot locating pockets (R2.7)",
          (zc - (P.VAULT_BORE / 2 - P.VAULT_CLEAR)) > groove_top,
          f"{zc - (P.VAULT_BORE / 2 - P.VAULT_CLEAR) - groove_top:.2f} mm")
    if bases is not None:
        # the seat contract, measured in the same assembled pose the demo uses
        vf0 = geo.stamp_pose_origin(vf, P.TILE / 2, -P.WALL_T + P.WALL_T / 2)
        w0 = geo.place_wheel_in_bore(w, 0.0, -P.WALL_T)
        lip_face = -P.WALL_T + P.VAULT_LIP_D
        check("wheel seats against the back lip (axial seat, R2.7/R5.1)",
              abs(w0.bounds[0][1] - lip_face) <= 0.05,
              f"wheel back {w0.bounds[0][1]:.2f} vs lip {lip_face:.2f}")
        clash = geo.intersection([w0, vf0], engine="manifold")
        vol = 0.0 if clash is None else float(clash.volume)
        check("wheel runs clear in the bore (R2.2/R2.7)", vol <= 1e-6,
              f"{vol:.3f} mm3 interference")

    # -- new tiles ----------------------------------------------------------
    fm = parts["floor_mosaic"]
    check("mosaic floor surface keeps the tile rim",
          np.allclose(fm.extents[:2], [rim, rim], atol=0.02), f"{fm.extents[:2]}")
    mtop = P.BASE_H + P.FLOOR_MOSAIC_H
    inlay = mtop - P.FLOOR_MOSAIC_INLAY_DROP
    check("mosaic inlay (ring + cross) sits below the walkable plane so the "
          "5-ft joint reads over the medallion (R7.15)",
          abs(top_z(fm, 0.0, 10.5) - inlay) <= 0.1
          and abs(top_z(fm, 0.0, 0.0) - inlay) <= 0.1,
          f"ring {top_z(fm, 0.0, 10.5):.2f}, cross {top_z(fm, 0.0, 0.0):.2f}, "
          f"walkable plane {mtop:.2f}")
    check(f"mosaic medallion field is recessed "
          f"{P.FLOOR_MOSAIC_MED_D:.1f} into the surface",
          abs((mtop - top_z(fm, 0.0, 13.0)) - P.FLOOR_MOSAIC_MED_D) <= 0.1,
          f"{mtop - top_z(fm, 0.0, 13.0):.2f} mm recess")
    fg = parts["floor_grate"]
    pit = (P.BASE_H + P.FLOOR_GRATE_H) - P.FLOOR_GRATE_PIT_D
    check("grate has a bar", solid_at(fg, [0, 0, pit + P.FLOOR_GRATE_BAR_H - 0.2]))
    check("grate is open between bars",
          not solid_at(fg, [2.25, 2.25, pit + P.FLOOR_GRATE_BAR_H - 0.2]))
    check("grate keeps a solid plate under the pit (R1.1)",
          pit - P.BASE_H >= 0.6, f"{pit - P.BASE_H:.2f} mm under the pit")
    wa = parts["wall_arch"]
    check("arch passage pierces the wall",
          pocket_open(wa, [0, -P.WALL_T, 8 + P.SURFACE_H], [0, 1, 0], 2 * P.WALL_T))
    check("arch keeps a lintel", solid_at(wa, [0, 0, 28 + P.SURFACE_H]))
    wp = parts["wall_pilaster"]
    check("pilaster half-column projects from the wall",
          wp.extents[1] > P.WALL_T + 2, f"{wp.extents[1]:.1f}")
    ss = parts["stairs_spiral"]
    check("spiral stair reaches one storey",
          abs(ss.extents[2] - (P.BASE_H + P.STAIR_H)) < 0.02, f"{ss.extents[2]:.1f}")
    sar = parts["sarcophagus"]
    check("sarcophagus fits a tile", max(sar.extents[:2]) <= P.TILE + 0.01,
          f"{sar.extents[:2]}")

    # -- material / feature pieces -----------------------------------------
    for name in ("wall_rubble", "wall_wood", "wall_steel", "wall_art",
                 "wall_window", "wall_mossy"):
        m = parts[name]
        check(f"{name} is a 2in wall", m.extents[1] >= P.WALL_T - 0.1, f"Y {m.extents[1]:.1f}")
    check("window pierces the wall",
          pocket_open(parts["wall_window"], [0, -P.WALL_T, 14 + P.SURFACE_H],
                      [0, 1, 0], 2 * P.WALL_T))
    check("mossy wall has a broken top",
          parts["wall_mossy"].extents[2] < P.WALL_SURFACE_H - 0.5,
          f"{parts['wall_mossy'].extents[2]:.1f}")
    check("table fits inside a tile",
          max(parts["table"].extents[:2]) <= P.TILE + 0.01)
    fp = parts["fireplace"]
    # The hearth is a wall SURFACE on base_swall_2x1: the firebox is authored in
    # the historic frame and lifted SURFACE_H, so every probe is taken on the
    # as-built mesh at the assembled height (R7.9/R7.12). The straight section
    # runs 11..17, the gable apex is 29, the mouth is at y=+8, the back wall
    # spans y -8..2 and the back face is -8.
    check("fireplace firebox is open from the room face",
          pocket_open(fp, [0.0, 9.0, 15.0], [0, -1, 0], 6.5))
    check("fireplace firebox clear width is 24 (as built)",
          pocket_open(fp, [-11.9, 6.0, 15.0], [1, 0, 0], 23.8)
          and solid_at(fp, [-12.2, 6.0, 15.0]) and solid_at(fp, [12.2, 6.0, 15.0]),
          "24 mm clear between the jambs")
    check("fireplace firebox gable tops out at the authored apex (29)",
          not solid_at(fp, [0.0, 5.0, 28.5])
          and solid_at(fp, [0.0, 5.0, 29.4]),
          "opening is a gable, not a rectangle")
    check("fireplace keeps its 10 mm back wall and a solid back face",
          pocket_open(fp, [0.0, 6.0, 20.0], [0, -1, 0], 3.8)
          and solid_at(fp, [0.0, 1.5, 20.0])
          and solid_at(fp, [0.0, -5.0, 20.0])
          and fp.bounds[0][1] <= -7.9,
          "opening backs at y=2, back face at y=-8")
    check("fireplace has a projecting mantel", fp.extents[1] >= 18, f"{fp.extents[1]:.1f}")

    # -- catacomb walls -----------------------------------------------------
    # wall surfaces are lifted SURFACE_H off the one-piece frame, so the niche
    # probes move up with them (the niche is authored at z 8..22).
    wn = parts["wall_niche"]
    check("ossuary niche is open from the room face",
          pocket_open(wn, [-13, 7.0, 15 + P.SURFACE_H], [0, -1, 0], 4.0))
    check("ossuary niche is backed by solid wall",
          solid_at(wn, [-13, 1.0, 15 + P.SURFACE_H]))
    wc = parts["wall_crypt"]
    check("tomb niche is open from the room face",
          pocket_open(wc, [0, 7.0, 15 + P.SURFACE_H], [0, -1, 0], 4.0))
    check("tomb niche is backed by solid wall",
          solid_at(wc, [0, 1.0, 15 + P.SURFACE_H]))
    check("tomb sarcophagus lid sits in the niche",
          solid_at(wc, [0, 4.0, 7.5 + P.SURFACE_H]))

    # -- new props ----------------------------------------------------------
    for name in ("cupboard", "statue", "gold_pile"):
        m = parts[name]
        check(f"{name} fits inside a tile", max(m.extents[:2]) <= P.TILE + 0.01,
              f"{m.extents[:2]}")
    check("cupboard is open at the front",
          pocket_open(parts["cupboard"], [0, 8, 15], [0, -1, 0], 6.0))

    # -- filler walls -------------------------------------------------------
    wl = parts["wall_long"]
    check("3in wall is 76.2 x 12.7",
          abs(wl.extents[0] - 3 * P.GRID) < 0.02 and abs(wl.extents[1] - P.WALL_T) < 0.02,
          f"{wl.extents[:2]}")
    wt = parts["wall_tiny"]
    check("1in base wall is 25.4 x 12.7",
          abs(wt.extents[0] - P.GRID) < 0.02 and abs(wt.extents[1] - P.WALL_T) < 0.02,
          f"{wt.extents[:2]}")

    # -- props --------------------------------------------------------------
    for name in ("chest", "barrel", "brazier", "treasure"):
        m = parts[name]
        check(f"{name} fits inside a tile", max(m.extents[:2]) <= P.TILE + 0.01,
              f"{m.extents[:2]}")
    fr = parts["frieze"]
    check("frieze fits the wall recess",
          fr.extents[0] <= P.FRIEZE_X - 0.1
          and fr.extents[1] <= (P.FRIEZE_Z1 - P.FRIEZE_Z0) - 0.1,
          f"{fr.extents[:2]}")
    check("frieze slips into the recess with clearance",
          (P.FRIEZE_X - fr.extents[0]) / 2 >= P.CLEAR_MIN
          and ((P.FRIEZE_Z1 - P.FRIEZE_Z0) - fr.extents[1]) / 2 >= P.CLEAR_MIN,
          f"{(P.FRIEZE_X - fr.extents[0]) / 2:.2f} mm")

    # -- nature floors: the pattern must survive the surface mount (R1.1) ---
    # A nature floor is now a decorated top on a solid plate (base_floor under
    # it), so the two things that can quietly go wrong are a flattened texture
    # and a plate so thin the slicer eats it. Both are probed on the as-built
    # mesh (R7.9): the deepest hollow must leave NATURE_PLATE_MIN of material
    # above the surface underside.
    for name in ("floor_dirt", "floor_moss", "floor_maple", "floor_gravel",
                 "floor_litter", "floor_bedrock",
                 "floor_grass", "floor_earth", "floor_meadow"):
        m = parts[name]
        half = (P.TILE - 2 * P.LOCATE_CLEAR) / 2 - 0.2
        tops = [top_z(m, x, y) for x in np.linspace(-half, half, 9)
                for y in np.linspace(-half, half, 9)]
        tops = [t for t in tops if np.isfinite(t)]
        hi = float(m.bounds[1][2])          # the declared top is the peak
        lo = min(tops)                      # a grid can only over-estimate it
        check(f"{name} still carries at least {P.NATURE_MIN_RELIEF:.1f} mm of "
              f"pattern relief (not flattened by the mount)",
              hi - lo >= P.NATURE_MIN_RELIEF,
              f"{hi - lo:.2f} mm deepest -> highest")
        check(f"{name} keeps >= {P.NATURE_PLATE_MIN:.1f} mm of plate under its "
              f"relief (R1.1)", lo - P.BASE_H >= P.NATURE_PLATE_MIN - 1e-6,
              f"{lo - P.BASE_H:.2f} mm under the deepest hollow")

    # -- nature floor tiles: the SURFACE gates above cover every one of them ---
    # (footprint, pattern relief, socket band and the connector live in the
    # floor-surface block; the tiles themselves carry no socket any more)

    gt = parts["grass_tuft"]
    check("grass tuft is 6-10 mm tall", 6.0 <= gt.extents[2] <= 10.0,
          f"{gt.extents[2]:.2f}")
    check("grass tuft socket is open from the bed",
          pocket_open(gt, [0, 0, 0.05], [0, 0, 1], P.TUFT_SOCKET_DEPTH - 0.2))
    check("grass tuft socket leaves >=0.8 mm wall",
          P.TUFT_BASE_R - P.TUFT_SOCKET_D / 2 >= 0.8,
          f"{P.TUFT_BASE_R - P.TUFT_SOCKET_D / 2:.2f}")

    bu = parts["bush"]
    check("bush fits a tile", max(bu.extents[:2]) <= P.TILE + 0.01, f"{bu.extents[:2]}")
    check("bush is 12-25 mm tall", 12.0 <= bu.extents[2] <= 25.0, f"{bu.extents[2]:.2f}")
    check("bush has a flat bed", abs(bu.bounds[0][2]) < 1e-3, f"z0 {bu.bounds[0][2]:.3f}")

    lg = parts["log"]
    check("log fits a tile", max(lg.extents[:2]) <= P.TILE + 0.01, f"{lg.extents[:2]}")
    check("log has a flat bed", abs(lg.bounds[0][2]) < 1e-3, f"z0 {lg.bounds[0][2]:.3f}")
    check("log is 30-45 mm long", 30.0 <= lg.extents[0] <= 45.0, f"{lg.extents[0]:.1f}")

    tt = parts["tree_trunk"]
    tc = parts["tree_canopy"]
    check("tree trunk fits a tile", max(tt.extents[:2]) <= P.TILE + 0.01,
          f"{tt.extents[:2]}")
    check("tree canopy fits a tile", max(tc.extents[:2]) <= P.TILE + 0.01,
          f"{tc.extents[:2]}")
    check("tree peg/socket clearance >= 0.1 mm/side",
          (P.TREE_SOCKET_D - P.TREE_PEG_D) / 2 >= P.CLEAR_MIN,
          f"{(P.TREE_SOCKET_D - P.TREE_PEG_D) / 2:.2f} mm")
    check("tree canopy socket is open from the bed",
          pocket_open(tc, [0, 0, 0.05], [0, 0, 1], P.TREE_SOCKET_DEPTH - 0.2))
    check("tree trunk peg is solid at the top",
          solid_at(tt, [0, 0, P.TREE_TRUNK_H + 2.0]))
    check("tree assembled height is 55-80 mm",
          55.0 <= P.TREE_TRUNK_H + P.TREE_CANOPY_H <= 80.0,
          f"{P.TREE_TRUNK_H + P.TREE_CANOPY_H:.1f}")

    # -- spec conformance: bed footprint + height ---------------------------
    check("spec constants: 25.4 grid / 50.8 tile / 6 base / 12.7 wall",
          abs(P.GRID - 25.4) < 1e-6 and abs(P.TILE - 50.8) < 1e-6
          and abs(P.BASE_H - 6.0) < 1e-6 and abs(P.WALL_T - 12.7) < 1e-6)
    # (the nature floors are surfaces now: their 50.5 rim, skirt and declared
    # height are gated in the floor-surface block; nothing of theirs beds at z=0)
    WALL_SPEC = {
        "wall_straight": (P.TILE, P.WALL_T),
        "wall_long": (3 * P.GRID, P.WALL_T),
        "wall_tiny": (P.GRID, P.WALL_T),
        "wall_niche": (P.TILE, P.WALL_T),
        "wall_crypt": (P.TILE, P.WALL_T),
        "wall_arch": (P.TILE, P.WALL_T),
        "wall_pilaster": (P.TILE, P.WALL_T),
        "wall_rubble": (P.TILE, P.WALL_T),
        "wall_wood": (P.TILE, P.WALL_T),
        "wall_steel": (P.TILE, P.WALL_T),
        "wall_art": (P.TILE, P.WALL_T),
        "wall_window": (P.TILE, P.WALL_T),
        "wall_mossy": (P.TILE, P.WALL_T),
        "door_jamb": (P.TILE, P.WALL_T),
        "door_single_jamb": (P.TILE, P.WALL_T),
    }
    for name, (ex, ey) in WALL_SPEC.items():
        if name in wall_surfaces:       # converted: gated as a SURFACE above
            continue
        m = parts[name]
        lo, hi = bed_box(m)
        check(f"{name} bed footprint is {ex:.1f} x {ey:.1f}",
              abs((hi[0] - lo[0]) - ex) <= 0.15
              and abs((hi[1] - lo[1]) - ey) <= 0.15
              and abs(lo[2]) < 1e-3, f"{hi[0]-lo[0]:.1f}x{hi[1]-lo[1]:.1f}")
        if name != "wall_mossy":
            check(f"{name} height is 31.4",
                  abs(m.bounds[1][2] - P.WALL_TOTAL) < 0.15,
                  f"{m.bounds[1][2]:.1f}")

    # -- stair --------------------------------------------------------------
    s = parts["stair"]
    check("stair is 50.8 x 50.8 x 31.4",
          np.allclose(s.extents[:2], [P.TILE, P.TILE], atol=0.02)
          and abs(s.extents[2] - (P.BASE_H + P.STAIR_H)) < 0.02, f"{s.extents}")
    check("stair high end reaches the top step",
          solid_at(s, [P.TILE / 2 - 2, 0, P.BASE_H + P.STAIR_H - 0.5]))
    check("stair low end is open above the first step",
          pocket_open(s, [-P.TILE / 2 + 2, 0, P.BASE_H + P.STAIR_H - 0.5], [0, 0, 1], 1.5))

    # -- derived material bridge (R8.1) ------------------------------------
    try:
        mp = webpath("materials.json")
        derived = (os.path.exists(mp)
                   and json.load(open(mp, encoding="utf-8")) == materials.viewer_json())
        check("web/materials.json is derived from src/materials.py (R8.1)",
              derived, os.path.relpath(mp, os.path.dirname(os.path.dirname(mp))))
    except Exception as exc:
        check("web/materials.json is derived from src/materials.py (R8.1)",
              False, str(exc))

    if bases is not None:
        _check_bases(bases, parts)

    # -- theme sets: membership is derived, and every set must be complete ----
    # (the GLBs/READMEs are written by sets.write_all before this runs)
    import sets
    sets.run_checks()

    finish()
