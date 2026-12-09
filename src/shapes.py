"""Shape lab: parametric generators for forms beyond the tile kit.

Each builder returns a watertight, one-body mesh in PRINT orientation. The lab
(`src/shape_lab.py`) sweeps `variant=0..9`, renders metrics-only views, and runs
the verifier. Techniques are documented in `docs/SHAPE-TECHNIQUES.md`.
"""
import numpy as np
import trimesh
from shapely.geometry import Polygon, Point, LineString
from trimesh.boolean import union, difference, intersection


# ----------------------------------------------------------------- helpers
def clean(m):
    m.process(validate=True)
    if not m.is_watertight:
        trimesh.repair.fill_holes(m)
        trimesh.repair.fix_normals(m)
        m.process(validate=True)
    return m


def rect_pts(sx, sy, z, cx=0.0, cy=0.0):
    return np.array([[cx + sx / 2, cy + sy / 2, z], [cx - sx / 2, cy + sy / 2, z],
                     [cx - sx / 2, cy - sy / 2, z], [cx + sx / 2, cy - sy / 2, z]])


def frustum(sx0, sy0, z0, sx1, sy1, z1, cx=0.0, cy=0.0):
    return trimesh.convex.convex_hull(
        np.vstack([rect_pts(sx0, sy0, z0, cx, cy), rect_pts(sx1, sy1, z1, cx, cy)]))


def catmull(pts, n=8):
    pts = np.asarray(pts, float)
    P = np.vstack([pts[0], pts, pts[-1]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t +
                              (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return np.array(out)


def tube(path, radius, sections=10, end_radius=None):
    path = np.asarray(path, float)
    prof = Point(0, 0).buffer(radius, quad_segs=sections)
    return trimesh.creation.sweep_polygon(prof, path, cap=True)


def leaf_polygon(length, width, serr=0.18):
    n = 9
    ys = np.linspace(-length / 2, length / 2, n)
    side = []
    for i, y in enumerate(ys):
        t = max(0.0, 1.0 - (abs(y) / (length / 2)) ** 1.5)
        x = width / 2 * t
        if 0 < i < n - 1 and i % 2 == 0:
            x *= 1.0 - serr
        side.append((x, y))
    pts = side + [(-x, y) for (x, y) in reversed(side)]
    return Polygon(pts).buffer(0)


def _place(mesh, x, y, z, rz=0.0, rx=0.0, ry=0.0):
    R = trimesh.transformations.euler_matrix(rx, ry, rz, "sxyz")
    m = mesh.copy()
    m.apply_transform(R)
    m.apply_translation([x, y, z])
    return m


# ------------------------------------------------------------------- teapot
def teapot(variant=0):
    v = variant % 10
    R = 11.5 + 0.55 * v
    H = 15 + 0.5 * v
    prof = [(0, 0), (R * 0.75, 0), (R, 2.5), (R * 0.98, H * 0.55),
            (R * 0.62, H * 0.86), (R * 0.62, H), (0, H)]
    body = trimesh.creation.revolve(np.array(prof, float), sections=64)
    lid = trimesh.creation.revolve(np.array(
        [(0, H), (R * 0.62, H), (R * 0.58, H + 1.2), (R * 0.25, H + 2.2), (0, H + 2.2)],
        float), sections=64)
    knob = trimesh.creation.icosphere(subdivisions=2, radius=2.2)
    knob.apply_translation([0, 0, H + 2.9])
    parts = [body, lid, knob]
    sp = [(R * 0.8, 0, H * 0.42), (R + 1.5, 0, H * 0.5),
          (R + 4, 0, H * 0.68), (R + 6.5, 0, H * 0.92)]
    parts.append(tube(catmull(sp, 6), 2.2 + 0.1 * (v % 3)))
    hp = [(-R * 0.8, 0, H * 0.78), (-R - 2.0, 0, H * 0.72),
          (-R - 4.0, 0, H * 0.55), (-R - 3.0, 0, H * 0.34), (-R * 0.75, 0, H * 0.28)]
    parts.append(tube(catmull(hp, 6), 1.6))
    body = union(parts, engine="manifold")
    # open the spout tip (the blind verifier flagged a capped spout)
    spath = catmull(sp, 6)
    d = spath[-1] - spath[-2]
    d = d / np.linalg.norm(d)
    bore = trimesh.creation.cylinder(radius=0.9, height=5.0, sections=24)
    bore.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], d))
    bore.apply_translation(spath[-1] - d * 2.0)
    return clean(difference([body, bore], engine="manifold"))


# --------------------------------------------------------------------- tree
def tree(variant=0):
    v = variant % 10
    T = 4.6 + 0.22 * v
    H = 18 + 0.9 * v
    prof = [(0, 0), (T * 1.25, 0), (T * 0.9, 2), (T * 0.5, H * 0.35),
            (T * 0.35, H * 0.7), (T * 0.32, H), (0, H)]
    trunk = trimesh.creation.revolve(np.array(prof, float), sections=10)
    parts = [trunk]
    nb = 2 + v % 3
    for k in range(nb):
        a = 2 * np.pi * k / nb + 0.4
        z0 = H * (0.62 + 0.15 * (k % 2))
        reach = 5.5 + v % 4
        dx, dy = np.cos(a) * reach, np.sin(a) * reach
        end = np.array([dx, dy, H * 1.02])
        path = catmull([(0, 0, z0), (dx * 0.45, dy * 0.45, z0 + (end[2] - z0) * 0.35),
                        (dx * 0.8, dy * 0.8, z0 + (end[2] - z0) * 0.75), end], 6)
        parts.append(tube(path, 1.25))
    ncl = 5 + v % 5
    for k in range(ncl):
        a = 2 * np.pi * k / ncl + 0.3
        rad = 2.4 + (v % 4) * 0.7
        x, y = np.cos(a) * rad, np.sin(a) * rad
        z = H * 1.0 + 2.0 + np.sin(k * 1.7) * 1.6
        s = trimesh.creation.icosphere(subdivisions=2, radius=4.0 + (k % 3) * 0.8)
        s.apply_translation([x, y, z])
        parts.append(s)
    body = union(parts, engine="manifold")
    if v % 2 == 0:
        body = trimesh.smoothing.filter_taubin(body, lamb=0.5, nu=0.53, iterations=5)
    return clean(body)


# -------------------------------------------------------------------- vines
def vines(variant=0):
    """Free-standing climbing tendril: helical stem + leaves on a round base.

    The old square plate made the blind verifier read it as a tile with an
    S-ridge; removing the plate and adding real leaves fixed the read.
    """
    v = variant % 10
    rng = np.random.default_rng(700 + v)
    base = trimesh.creation.cylinder(radius=9.0, height=2.0, sections=48)
    base.apply_translation([0, 0, 1.0])
    turns = 1.8 + 0.08 * v
    rad = 6.0 + 0.15 * v
    hh = 18 + 0.6 * v
    tt = np.linspace(0, 1, 90)
    path = np.column_stack([rad * np.cos(2 * np.pi * turns * tt),
                            rad * np.sin(2 * np.pi * turns * tt), 2 + hh * tt])
    parts = [base, tube(path, 1.1 + 0.05 * (v % 3))]
    nleaf = 12 + v
    for k in range(nleaf):
        idx = int((k + 0.4) / nleaf * (len(path) - 1))
        x, y, z = path[idx]
        rr = np.hypot(x, y) or 1.0
        ox, oy = x / rr, y / rr
        lf = trimesh.creation.extrude_polygon(
            leaf_polygon(10 + rng.uniform(-1, 2), 5.0 + rng.uniform(-0.8, 1.2)), height=1.2)
        ang = np.arctan2(oy, ox) + rng.uniform(-0.6, 0.6)
        lf = _place(lf, x + ox * 3.0, y + oy * 3.0, z - 0.3, rz=ang,
                    rx=rng.uniform(-0.25, 0.25), ry=rng.uniform(-0.25, 0.25))
        parts.append(lf)
    return clean(union(parts, engine="manifold"))


# -------------------------------------------------------------------- chair
def chair(variant=0):
    v = variant % 10
    seat_h = 15 + 0.4 * v
    sw, sd = 24 + 0.4 * v, 22
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            lx, ly = sx * (sw / 2 - 3), sy * (sd / 2 - 3)
            parts.append(frustum(3.2, 3.2, 0, 2.2, 2.2, seat_h + 0.5, cx=lx, cy=ly))
    parts.append(frustum(sw, sd, seat_h, sw - 1.2, sd - 1.2, seat_h + 2.6))
    if v % 2 == 0:
        zh = seat_h + 13 + 0.6 * v
        for sx in (-1, 1):
            parts.append(frustum(2.6, 2.6, seat_h + 1.0, 2.0, 2.0, zh,
                                 cx=sx * (sw / 2 - 3), cy=-sd / 2 + 2))
        for z in np.linspace(seat_h + 5, zh - 2, 3):
            b = trimesh.creation.box(extents=[sw - 8, 1.8, 2.2])
            b.apply_translation([0, -sd / 2 + 2, z])
            parts.append(b)
    return clean(union(parts, engine="manifold"))


# --------------------------------------------------------------------- lamp
def lamp(variant=0):
    """Oil lamp: squat revolved body, wick spout, handle loop, lid/knob."""
    v = variant % 10
    R = 9.5 + 0.35 * v
    H = 7.5 + 0.4 * v
    prof = [(0, 0), (R * 0.62, 0), (R, 2.0), (R * 0.9, H * 0.55),
            (R * 0.5, H), (0, H)]
    body = trimesh.creation.revolve(np.array(prof, float), sections=64)
    lid = trimesh.creation.revolve(np.array(
        [(0, H), (R * 0.5, H), (R * 0.45, H + 1.0), (0, H + 1.0)], float), sections=64)
    knob = trimesh.creation.icosphere(subdivisions=2, radius=1.4)
    knob.apply_translation([0, 0, H + 1.8])
    parts = [body, lid, knob]
    sp = [(R * 0.8, 0, H * 0.5), (R + 2, 0, H * 0.8), (R + 5, 0, H * 1.15)]
    spath = catmull(sp, 6)
    parts.append(tube(spath, 1.8))
    tip = spath[-1]
    # wick + flame: a clear lamp cue (the blind verifier read the bare spout as a peg)
    wick = trimesh.creation.cylinder(radius=0.55, height=2.6, sections=16)
    wick.apply_translation([tip[0], tip[1], tip[2] + 1.3])
    parts.append(wick)
    flame = trimesh.creation.icosphere(subdivisions=2, radius=1.7)
    flame.apply_scale([0.7, 0.7, 1.25])
    flame.apply_translation([tip[0], tip[1], tip[2] + 3.6])
    parts.append(flame)
    hp = [(-R * 0.8, 0, H * 0.7), (-R - 1.5, 0, H * 0.6),
          (-R - 2.0, 0, H * 0.35), (-R * 0.7, 0, H * 0.25)]
    parts.append(tube(catmull(hp, 6), 1.2))
    return clean(union(parts, engine="manifold"))


# ---------------------------------------------------------------- leaf pile
def leaf_pile(variant=0):
    v = variant % 10
    rng = np.random.default_rng(800 + v)
    R = 17 + 0.6 * v
    base = trimesh.creation.cylinder(radius=R, height=1.5, sections=48)
    base.apply_translation([0, 0, 0.75])
    # low mound so every leaf has something to sit on (connectivity)
    r0 = R * 0.92
    dome = trimesh.creation.icosphere(subdivisions=2, radius=r0)
    dome.apply_scale([1, 1, 0.32])
    dome.apply_translation([0, 0, 1.5])
    dome = intersection([dome, trimesh.creation.box(extents=[3 * R, 3 * R, 20],
                                                    transform=trimesh.transformations.translation_matrix([0, 0, 1.4 + 10]))])
    parts = [base, dome]
    n = 16 + 2 * v
    for k in range(n):
        a = rng.uniform(0, 2 * np.pi)
        rr = r0 * 0.72 * np.sqrt(rng.uniform(0, 1))
        hdome = 1.5 + 0.32 * np.sqrt(max(0.0, r0 * r0 - rr * rr))
        x, y = np.cos(a) * rr, np.sin(a) * rr
        z = hdome - 0.55 + rng.uniform(0, 0.1)   # always embedded in the mound
        Lw = 10 + rng.uniform(-1, 2)
        Ww = 5.2 + rng.uniform(-0.8, 1.2)
        poly = leaf_polygon(Lw, Ww).buffer(0.5, join_style=1)   # rounded tips, not shards
        lf = trimesh.creation.extrude_polygon(poly, height=1.5)
        vein = trimesh.creation.box(extents=[0.5, 0.75 * Lw, 0.4])
        vein.apply_translation([0, 0, 1.6])
        lf = union([lf, vein], engine="manifold")
        lf = _place(lf, x, y, z, rz=rng.uniform(0, 2 * np.pi),
                    rx=rng.uniform(-0.3, 0.3), ry=rng.uniform(-0.3, 0.3))
        parts.append(lf)
    return clean(union(parts, engine="manifold"))


# ---------------------------------------------------------------- wood door
def wood_door(variant=0):
    """Tall planked door leaf with hinge barrels/straps and a latch.

    The tall aspect + hinges + latch are purpose cues; the first version read as
    a flat hatch to the blind verifier.
    """
    v = variant % 10
    W = 25 + 0.3 * v
    Hd = 40 + 0.4 * v
    prof = Polygon([(-W / 2, -Hd / 2), (W / 2, -Hd / 2), (W / 2, Hd / 2), (-W / 2, Hd / 2)])
    prof = prof.buffer(-1.5, join_style=2)
    leaf = trimesh.creation.extrude_polygon(prof, height=3.0)
    adds = []
    # hinges on the -X edge: barrel along Y + strap onto the face + rivets
    for y in (-Hd * 0.26, Hd * 0.26):
        barrel = trimesh.creation.cylinder(radius=1.1, height=Hd * 0.3, sections=16)
        barrel.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
        barrel.apply_translation([-W / 2 + 0.9, y, 1.5]); adds.append(barrel)
        adds.append(trimesh.creation.box(
            extents=[8.0, 2.0, 0.9],
            transform=trimesh.transformations.translation_matrix([-W / 2 + 4.0, y, 3.35])))
        for x in (-W / 2 + 3.0, -W / 2 + 6.0):
            r = trimesh.creation.icosphere(subdivisions=1, radius=0.6)
            r.apply_translation([x, y, 3.4]); adds.append(r)
    # latch + pull ring on the +X edge
    adds.append(trimesh.creation.box(extents=[3.0, 3.0, 1.0],
                                     transform=trimesh.transformations.translation_matrix([W / 2 - 2.5, 0, 3.5])))
    ring = trimesh.creation.torus(major_radius=2.0, minor_radius=0.5,
                                  major_segments=24, minor_segments=8)
    ring.apply_translation([W / 2 - 4.5, 0, 3.0]); adds.append(ring)
    body = union([leaf] + adds, engine="manifold")
    cuts = []
    for x in np.linspace(-W / 2 + 4, W / 2 - 4, 4 + v % 3):
        cuts.append(trimesh.creation.box(
            extents=[0.65, Hd - 10, 1.0],
            transform=trimesh.transformations.translation_matrix([x, 0, 3.0])))
    return clean(difference([body, union(cuts, engine="manifold")], engine="manifold"))


# --------------------------------------------------------------- metal door
def metal_door(variant=0):
    """Tall riveted steel door: hinge straps on one edge + central locking wheel."""
    v = variant % 10
    W = 25 + 0.3 * v
    Hd = 40 + 0.4 * v
    prof = Polygon([(-W / 2, -Hd / 2), (W / 2, -Hd / 2), (W / 2, Hd / 2), (-W / 2, Hd / 2)])
    prof = prof.buffer(-1.5, join_style=2)
    leaf = trimesh.creation.extrude_polygon(prof, height=3.0)
    adds = []
    # hinges on the -X edge (door cue)
    for y in (-Hd * 0.26, Hd * 0.26):
        barrel = trimesh.creation.cylinder(radius=1.1, height=Hd * 0.3, sections=16)
        barrel.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
        barrel.apply_translation([-W / 2 + 0.9, y, 1.5]); adds.append(barrel)
        adds.append(trimesh.creation.box(
            extents=[8.0, 2.0, 0.9],
            transform=trimesh.transformations.translation_matrix([-W / 2 + 4.0, y, 3.35])))
        for x in (-W / 2 + 3.0, -W / 2 + 6.0):
            r = trimesh.creation.icosphere(subdivisions=1, radius=0.6)
            r.apply_translation([x, y, 3.4]); adds.append(r)
    # central wheel + spokes
    wheel = trimesh.creation.annulus(r_min=3.2, r_max=4.6, height=1.2)
    wheel.apply_translation([0, 0, 3.4]); adds.append(wheel)
    for k in range(4 + v % 2):
        a = np.pi * k / (4 + v % 2)
        sp = trimesh.creation.box(extents=[7.5, 1.1, 1.0])
        sp.apply_transform(trimesh.transformations.rotation_matrix(a, [0, 0, 1]))
        sp.apply_translation([0, 0, 3.4]); adds.append(sp)
    hub = trimesh.creation.cylinder(radius=1.6, height=1.6); hub.apply_translation([0, 0, 3.6]); adds.append(hub)
    # rivets on a grid
    for x in (-W / 2 + 3, 0, W / 2 - 3):
        for y in (-Hd / 2 + 3, -Hd / 6, Hd / 6, Hd / 2 - 3):
            r = trimesh.creation.icosphere(subdivisions=1, radius=0.6)
            r.apply_translation([x, y, 3.4]); adds.append(r)
    body = union([leaf] + adds, engine="manifold")
    cuts = []
    for x in (-W / 4, W / 4):
        cuts.append(trimesh.creation.box(extents=[0.8, Hd - 4, 1.0],
                                         transform=trimesh.transformations.translation_matrix([x, 0, 3.0])))
    for y in (-Hd / 4, Hd / 4):
        cuts.append(trimesh.creation.box(extents=[W - 4, 0.8, 1.0],
                                         transform=trimesh.transformations.translation_matrix([0, y, 3.0])))
    return clean(difference([body, union(cuts, engine="manifold")], engine="manifold"))


# --------------------------------------------------------------------- arch
def arch(variant=0):
    v = variant % 10
    W, Hd, t = 46.0, 38.0, 9.0
    outer = Polygon([(-W / 2, -Hd / 2), (W / 2, -Hd / 2), (W / 2, Hd / 2), (-W / 2, Hd / 2)])
    outer = outer.buffer(-1.0, join_style=2)
    span = 20 + 1.2 * v
    pier = Hd * 0.5
    spring = -Hd / 2 + pier
    if v % 3 == 0:                       # square opening
        hole = Polygon([(-span / 2, -Hd / 2 + 2), (span / 2, -Hd / 2 + 2),
                        (span / 2, spring + span / 2), (-span / 2, spring + span / 2)])
    elif v % 3 == 1:                     # round arch
        pts = [(-span / 2, -Hd / 2 + 2), (span / 2, -Hd / 2 + 2), (span / 2, spring)]
        for a in np.linspace(0, np.pi, 24):
            pts.append((np.cos(a) * span / 2, spring + np.sin(a) * span / 2))
        pts.append((-span / 2, spring))
        hole = Polygon(pts)
    else:                                # pointed arch
        hole = Polygon([(-span / 2, -Hd / 2 + 2), (span / 2, -Hd / 2 + 2),
                        (span / 2, spring), (0, spring + span * 0.55), (-span / 2, spring)])
    panel = outer.difference(hole.buffer(0))
    return clean(trimesh.creation.extrude_polygon(panel, height=t))


# -------------------------------------------------------------------- anvil
def anvil(variant=0):
    v = variant % 10
    L = 20 + 0.6 * v
    W = 9.0
    base = trimesh.creation.box(extents=[L * 0.78, W, 3.5])
    base.apply_translation([0, 0, 1.75])
    waist = frustum(L * 0.55, W * 0.7, 3.2, L * 0.42, W * 0.5, 7.0)
    top = frustum(L * 0.42, W * 0.5, 6.8, L, W * 0.9, 10.2)
    parts = [base, waist, top]
    # horn: cone tilted up so the underside clears
    tilt = np.radians(18 + 2 * v)
    horn = trimesh.creation.cone(radius=W * 0.42, height=L * 0.42, sections=32)
    horn.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2 - tilt, [0, 1, 0]))
    horn.apply_translation([L / 2 - 1.0, 0, 9.2])
    parts.append(horn)
    # heel block
    heel = trimesh.creation.box(extents=[L * 0.22, W * 0.8, 2.4])
    heel.apply_translation([-L / 2 + L * 0.11, 0, 11.2])
    parts.append(heel)
    return clean(union(parts, engine="manifold"))


SHAPES = {
    "teapot": teapot, "tree": tree, "vines": vines, "chair": chair, "lamp": lamp,
    "leaf_pile": leaf_pile, "wood_door": wood_door, "metal_door": metal_door,
    "arch": arch, "anvil": anvil,
}


def build(name, variant=0):
    return SHAPES[name](variant)
