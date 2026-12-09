#!/usr/bin/env python3
"""Nature kit: printable moss, grass, bushes, logs, trees, litter, pebbles, dirt.

Phase 2/3 of docs/NATURE-RENDERING.md. Organic masses use a metaball/SDF field
meshed with marching cubes, then smoothed and clipped to a flat bed. Everything is
one watertight volume in print orientation; tree canopy/trunk use a peg + socket
(Phase 6); the floor tiles have flat borders and the dirt tile has embedded stones.

Keep the triangle budget modest: field pitch is ~0.45 mm; smooth with Taubin, not
subdivision. The verifier (`src/verify_nature.py`) is the acceptance loop.
"""
from __future__ import annotations

import math

import numpy as np
import trimesh
from scipy import ndimage
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from trimesh.boolean import difference, intersection, union

import geo
import params as P


# --------------------------------------------------------------- field helpers
def _fit(a: np.ndarray, shape) -> np.ndarray:
    out = np.zeros(shape, np.float32)
    s = tuple(slice(0, min(a.shape[i], shape[i])) for i in range(3))
    out[s] = a[s]
    return out


def value_noise(shape, base: int = 4, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    g = rng.random((base, base, base)).astype(np.float32)
    g = ndimage.zoom(g, np.array(shape) / np.array(g.shape), order=1)
    return _fit(g, shape)


def fbm_field(shape, base: int = 4, octaves: int = 3, seed: int = 0) -> np.ndarray:
    acc = np.zeros(shape, np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        acc += amp * value_noise(shape, base * 2 ** o, seed + 17 * o)
        tot += amp
        amp *= 0.5
    return acc / max(tot, 1e-9)


def metaball_field(shape, pitch: float, origin, blobs) -> np.ndarray:
    xs = origin[0] + np.arange(shape[0]) * pitch
    ys = origin[1] + np.arange(shape[1]) * pitch
    zs = origin[2] + np.arange(shape[2]) * pitch
    x, y, z = np.meshgrid(xs, ys, zs, indexing="ij")
    f = np.zeros(shape, np.float32)
    for c, r, amp in blobs:
        d2 = (x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2
        f += (amp * np.exp(-d2 / max(r * r, 1e-9))).astype(np.float32)
    return f


def field_mesh(field: np.ndarray, pitch: float, origin, threshold: float = 0.55,
               smooth: int = 6) -> trimesh.Trimesh:
    """Marching-cubes a scalar field, padded so the surface closes inside the grid."""
    from skimage import measure

    field = np.pad(field, 1, mode="constant", constant_values=0.0)
    origin = np.asarray(origin, float) - pitch
    verts, faces, _, _ = measure.marching_cubes(
        field, level=float(threshold), spacing=(pitch, pitch, pitch))
    verts = verts + origin
    m = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    if m.volume < 0:
        m.invert()          # marching cubes winds inward for inside>threshold
    if smooth:
        trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=0.53, iterations=smooth)
    return m


def _edge(v, half, frac=0.14):
    t = np.clip((half - np.abs(v)) / max(half * frac, 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _clip_bottom(m, z0=0.0, z1=200.0, half=200.0):
    return intersection([m, geo.box(-half, half, -half, half, z0, z1)],
                        engine="manifold")


def _displace(m, amp=0.4, freq=0.35, seed=0.0):
    """Push vertices along their normals with smooth noise; topology is preserved."""
    v = m.vertices.copy()
    n = np.asarray(m.vertex_normals)
    p = v
    f = (np.sin(freq * (p[:, 0] + 1.3 * p[:, 1] + 0.7 * p[:, 2]) + seed * 1.7)
         + 0.5 * np.sin(freq * 2.1 * (p[:, 0] - p[:, 1] + 1.1 * p[:, 2]) + seed * 3.1))
    v += n * (amp * (f / 1.5))[:, None]
    m.vertices = v
    return m


# -------------------------------------------------------------------- grass
def grass_tuft(seed: int = 1) -> trimesh.Trimesh:
    """A clump of thick, leaning blades on a root plug with a 2.6 mm socket."""
    rng = np.random.default_rng(seed)
    parts = [geo.cyl(P.TUFT_BASE_R, 0.0, P.TUFT_BASE_H, sections=28)]
    for _ in range(P.TUFT_BLADES):
        h = rng.uniform(5.0, 8.0)
        w0, w1, t = P.TUFT_BLADE_W0, P.TUFT_BLADE_W1, P.TUFT_BLADE_T
        pts = [(-w0 / 2, 0.0), (w0 / 2, 0.0), (w1 / 2, h * 0.72),
               (w1 * 0.15, h), (-w1 / 2, h * 0.72)]
        blade = geo.prism_xz(pts, -t / 2, t / 2)
        blade.apply_transform(trimesh.transformations.rotation_matrix(
            rng.uniform(0.10, 0.50), [0, 1, 0]))
        blade.apply_transform(trimesh.transformations.rotation_matrix(
            rng.uniform(0, 2 * np.pi), [0, 0, 1]))
        blade.apply_translation([rng.uniform(-1.30, 1.30),
                                 rng.uniform(-1.30, 1.30), 0.55])
        parts.append(blade)
    body = union(parts, engine="manifold")
    socket = geo.cyl(P.TUFT_SOCKET_D / 2, -0.1, P.TUFT_SOCKET_DEPTH,
                     sections=20)
    return difference([body, socket], engine="manifold")


# --------------------------------------------------------------------- bush
def bush(seed: int = 1) -> trimesh.Trimesh:
    """A clump of overlapping lobes (not a smoothed sphere) on a small root disc."""
    R, H = P.BUSH_R, P.BUSH_H
    rng = np.random.default_rng(seed)

    core = trimesh.creation.icosphere(subdivisions=2, radius=R * 0.44)
    core.apply_scale([1.0, 1.0, 0.80])
    core.apply_translation([0, 0, H * 0.34])
    parts = [core]
    for k in range(P.BUSH_LOBES):
        a = 2 * np.pi * k / P.BUSH_LOBES + rng.uniform(-0.25, 0.25)
        rr = R * rng.uniform(0.25, 0.58)
        z = H * rng.uniform(0.28, 0.80)
        r = R * rng.uniform(0.25, 0.42)
        s = trimesh.creation.icosphere(subdivisions=2, radius=r)
        s.apply_scale([1.0, rng.uniform(0.82, 1.18), rng.uniform(0.70, 1.00)])
        s.apply_translation([rr * math.cos(a), rr * math.sin(a), z])
        parts.append(s)

    m = union(parts, engine="manifold")
    m = _displace(m, amp=0.45, freq=0.36, seed=seed)
    m = _displace(m, amp=0.30, freq=1.35, seed=seed + 3.0)
    m = _clip_bottom(m, 0.0, H + 3, R + 5)
    stem = geo.cyl(R * 0.22, 0.0, H * 0.55, sections=24)
    base = geo.cyl(R * 0.55, 0.0, 1.2, sections=32)
    return union([m, stem, base], engine="manifold")


# ---------------------------------------------------------------------- log
def log(seed: int = 1) -> trimesh.Trimesh:
    """Half-log with a flat bed, taper, slight bow, bark grooves and a broken end."""
    L, r = P.LOG_L, P.LOG_R
    body = trimesh.creation.cylinder(radius=r, height=L, sections=44)
    body.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    v = body.vertices.copy()
    x = v[:, 0]
    t = (x - x.min()) / max(x.max() - x.min(), 1e-9)
    s = 0.84 + 0.30 * t
    v[:, 1] *= s
    v[:, 2] *= s
    v[:, 1] += 1.8 * np.sin(np.pi * t)          # gentle plan-view bow
    body.vertices = v
    body = _clip_bottom(body, 0.0, 2 * r + 2, L)
    body.apply_translation([0, 0, 0])            # bed already at z=0

    cuts = []
    for a in (0.45, 1.05, 2.10, 2.65):
        g = trimesh.creation.box(extents=[L + 2, 0.8, 0.9])
        g.apply_transform(trimesh.transformations.rotation_matrix(a, [1, 0, 0]))
        g.apply_translation([0, r * math.cos(a), r + r * math.sin(a)])
        cuts.append(g)
    # break the +X end with a couple of angled wedges
    for a, y in ((0.35, -1.6), (-0.25, 1.8)):
        g = trimesh.creation.box(extents=[6, 3.0, 3.0])
        g.apply_transform(trimesh.transformations.rotation_matrix(a, [0, 1, 0]))
        g.apply_translation([L / 2 + 1.2, y, r * 0.9])
        cuts.append(g)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")

    stub = trimesh.creation.cylinder(radius=1.35, height=6.5, sections=16)
    d = np.array([0.55, 0.25, 0.80])
    d /= np.linalg.norm(d)
    mid = np.array([-L * 0.18, 0.0, r * 1.1]) + d * 3.0
    rot = trimesh.geometry.align_vectors([0, 0, 1], d)
    stub.apply_transform(rot)
    stub.apply_translation(mid)
    return union([body, stub], engine="manifold")


# --------------------------------------------------------------------- tree
def tree_trunk(seed: int = 1) -> trimesh.Trimesh:
    """Root flare + trunk + three self-supporting branches + a 3 mm top peg."""
    H, r = P.TREE_TRUNK_H, P.TREE_TRUNK_R
    parts = [
        geo.frustum(P.TREE_ROOT_D, P.TREE_ROOT_D, 0.0,
                    r * 2.2, r * 2.2, P.TREE_ROOT_H),
        geo.cyl(r, P.TREE_ROOT_H - 0.2, H, sections=28),
    ]
    for k in range(3):
        a = 2 * np.pi * k / 3 + 0.35
        tilt = 0.62
        d = np.array([math.cos(a) * math.sin(tilt),
                      math.sin(a) * math.sin(tilt), math.cos(tilt)])
        base = np.array([math.cos(a) * r * 0.55,
                         math.sin(a) * r * 0.55, H * (0.56 + 0.10 * k)])
        L = P.TREE_BRANCH_L * (1.0 - 0.10 * k)
        mid = base + d * L / 2
        br = trimesh.creation.cylinder(radius=P.TREE_BRANCH_R, height=L, sections=16)
        br.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], d))
        br.apply_translation(mid)
        parts.append(br)
    body = union(parts, engine="manifold")

    # a few vertical bark grooves (keep them shallow so the trunk stays one body)
    cuts = []
    for a in (0.4, 1.9, 3.6, 5.0):
        g = trimesh.creation.box(extents=[0.9, 0.9, H - 8])
        g.apply_transform(trimesh.transformations.rotation_matrix(a, [0, 0, 1]))
        g.apply_translation([r * math.cos(a), r * math.sin(a), H / 2 + 2])
        cuts.append(g)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")

    peg = geo.cyl(P.TREE_PEG_D / 2, H - 0.2, H + P.TREE_PEG_H, sections=20)
    return union([body, peg], engine="manifold")


def tree_canopy(seed: int = 1) -> trimesh.Trimesh:
    """A lobed, self-supporting conifer canopy with a 3.4 mm blind socket."""
    R, H = P.TREE_CANOPY_R, P.TREE_CANOPY_H
    # tiered conifer: small outward steps (<45 deg from vertical) create a lobed
    # silhouette without turning the canopy into a support-needing mushroom.
    prof = np.array([
        [0.0, 0.0], [R, 0.0],
        [R * 0.94, H * 0.10], [R * 0.82, H * 0.18], [R * 0.88, H * 0.26],
        [R * 0.70, H * 0.36], [R * 0.76, H * 0.44],
        [R * 0.54, H * 0.56], [R * 0.60, H * 0.64],
        [R * 0.36, H * 0.76], [R * 0.42, H * 0.84],
        [R * 0.18, H * 0.93], [1.8, H], [0.0, H],
    ])
    m = trimesh.creation.revolve(prof, sections=56, cap=True)
    v = m.vertices.copy()
    th = np.arctan2(v[:, 1], v[:, 0])
    rr = np.hypot(v[:, 0], v[:, 1])
    z = v[:, 2]
    n = (0.5 + 0.28 * np.sin(3.0 * th + 0.22 * z + seed)
         + 0.16 * np.sin(7.0 * th - 0.37 * z + 2.0 * seed)
         + 0.08 * np.sin(13.0 * th + 0.55 * z + 3.0 * seed))
    scale = 1.0 + 0.16 * (n - 0.5) * 2.0
    v[:, 0] = np.cos(th) * rr * scale
    v[:, 1] = np.sin(th) * rr * scale
    m.vertices = v
    m = _displace(m, amp=0.28, freq=1.25, seed=seed + 5.0)
    m = _clip_bottom(m, 0.0, H + 2, R + 4)
    socket = geo.cyl(P.TREE_SOCKET_D / 2, -0.1, P.TREE_SOCKET_DEPTH, sections=22)
    return difference([m, socket], engine="manifold")


# ------------------------------------------------------------- floor patterns
def _periodic_fbm(X, Y, T, seed, octaves=4):
    """Smooth noise built from integer-frequency waves; period exactly T."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(X, dtype=np.float64)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        fx = int(rng.integers(1, 3 + 2 * o))
        fy = int(rng.integers(1, 3 + 2 * o))
        px = float(rng.uniform(0, 2 * np.pi))
        py = float(rng.uniform(0, 2 * np.pi))
        out += amp * np.sin(2 * np.pi * fx * X / T + px) * \
            np.sin(2 * np.pi * fy * Y / T + py)
        total += amp
        amp *= 0.55
    return out / max(total, 1e-9)


def _periodic_value_noise(X, Y, T, n, seed):
    """Irregular, tileable value noise sampled with wrapped grid lookup."""
    rng = np.random.default_rng(seed)
    g = rng.random((n, n)).astype(np.float32)
    u = (X / T + 0.5) * n
    v = (Y / T + 0.5) * n
    return ndimage.map_coordinates(g, [u, v], order=1, mode="grid-wrap")


def _wrap_copies(cx, cy, r, T):
    """Centres plus wrapped copies so a feature crossing an edge continues on the
    neighbouring tile."""
    dxs, dys = [0.0], [0.0]
    if cx + r > T / 2:
        dxs.append(-T)
    if cx - r < -T / 2:
        dxs.append(T)
    if cy + r > T / 2:
        dys.append(-T)
    if cy - r < -T / 2:
        dys.append(T)
    return [(cx + dx, cy + dy) for dx in dxs for dy in dys]


def _jitter_grid(T, n, rng, jitter=0.35):
    step = T / n
    return [(-T / 2 + (i + 0.5) * step + rng.uniform(-jitter, jitter) * step,
             -T / 2 + (j + 0.5) * step + rng.uniform(-jitter, jitter) * step)
            for i in range(n) for j in range(n)]


def _near_corner(cx, cy, T, margin=7.5):
    h = T / 2
    return min(math.hypot(cx - sx * h, cy - sy * h)
               for sx in (-1, 1) for sy in (-1, 1)) < margin


def _largest_body(m):
    """Drop tiny boolean slivers; keep the printable body."""
    parts = m.split(only_watertight=False)
    if len(parts) <= 1:
        return m
    return max(parts, key=lambda b: abs(float(b.volume)))


def _tile_border(m, z, width=1.5):
    """Flatten a clean border ring so the tile edge butts cleanly."""
    T = P.TILE
    outer = geo.box(-T / 2, T / 2, -T / 2, T / 2, z, 20.0)
    inner = geo.box(-T / 2 + width, T / 2 - width,
                    -T / 2 + width, T / 2 - width, z, 20.0)
    cutter = difference([outer, inner], engine="manifold")
    return difference([m, cutter], engine="manifold")


def _heightfield_solid(xs, ys, top, bottom):
    """Closed slab whose top is a heightfield and bottom is flat."""
    nx, ny = len(xs), len(ys)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    tv = np.column_stack([X.ravel(), Y.ravel(), top.ravel()])
    bv = np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, bottom)])
    verts = np.vstack([tv, bv])
    tid = lambda i, j: i * ny + j
    bid = lambda i, j: nx * ny + i * ny + j
    faces = []
    for i in range(nx - 1):
        for j in range(ny - 1):
            faces += [[tid(i, j), tid(i + 1, j), tid(i + 1, j + 1)],
                      [tid(i, j), tid(i + 1, j + 1), tid(i, j + 1)]]
            faces += [[bid(i, j), bid(i + 1, j + 1), bid(i + 1, j)],
                      [bid(i, j), bid(i, j + 1), bid(i + 1, j + 1)]]
    for j in range(ny - 1):
        faces += [[tid(0, j), tid(0, j + 1), bid(0, j + 1)],
                  [tid(0, j), bid(0, j + 1), bid(0, j)]]
        faces += [[tid(nx - 1, j), bid(nx - 1, j), bid(nx - 1, j + 1)],
                  [tid(nx - 1, j), bid(nx - 1, j + 1), tid(nx - 1, j + 1)]]
    for i in range(nx - 1):
        faces += [[tid(i, 0), bid(i, 0), bid(i + 1, 0)],
                  [tid(i, 0), bid(i + 1, 0), tid(i + 1, 0)]]
        faces += [[tid(i, ny - 1), tid(i + 1, ny - 1), bid(i + 1, ny - 1)],
                  [tid(i, ny - 1), bid(i + 1, ny - 1), bid(i, ny - 1)]]
    m = trimesh.Trimesh(vertices=verts, faces=np.array(faces), process=True)
    m.fix_normals()
    if m.volume < 0:
        m.invert()
    return m


def _dirt_top(seed):
    T, n = P.TILE, P.DIRT_GRID
    xs = np.linspace(-T / 2, T / 2, n + 1)
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    rng = np.random.default_rng(seed)
    f = _periodic_fbm(X, Y, T, seed, octaves=4)
    fg = _periodic_fbm(X, Y, T, seed + 77, octaves=6)
    h = (0.30 + 0.28 * (0.5 + 0.5 * f)
         + P.DIRT_GRAIN * (0.5 + 0.5 * fg))

    for _ in range(P.DIRT_CLODS):
        cx = rng.uniform(-T / 2, T / 2)
        cy = rng.uniform(-T / 2, T / 2)
        r = rng.uniform(*P.DIRT_CLOD_R)
        amp = rng.uniform(0.45, 0.95) * P.DIRT_CLOD_H
        # all nine periodic images: the field itself must be periodic, not just
        # features that happen to cross an edge
        for dx in (-T, 0.0, T):
            for dy in (-T, 0.0, T):
                h += amp * np.exp(-((X - (cx + dx)) ** 2 +
                                   (Y - (cy + dy)) ** 2) / (r * r))

    phase = rng.uniform(0, 2 * np.pi)
    yc = 0.24 * T * np.sin(2 * np.pi * X / T + phase)
    for dy in (-T, 0.0, T):
        h -= P.DIRT_RUT_DEPTH * np.exp(-((Y - (yc + dy)) / P.DIRT_RUT_W) ** 2)

    # irregular tileable value noise for loose-soil grain (not a sine plaid)
    g1 = _periodic_value_noise(X, Y, T, 32, seed + 91)
    g2 = _periodic_value_noise(X, Y, T, 64, seed + 92)
    h += P.DIRT_GRAIN * (g1 - 0.5) * 2.0 + 0.10 * (g2 - 0.5) * 2.0

    h = np.clip(h, 0.06, 1.00)
    return xs, xs, P.BASE_H + h


# ------------------------------------------------------------------ dirt tile
def floor_dirt(seed: int = 1) -> trimesh.Trimesh:
    """Standard 2x2 loose-soil tile: periodic heightfield, clods and crumbs.
    No pegs, pads, flock pits or long crack cuts: a usable dirt floor."""
    T = P.TILE
    body = geo.box(-T / 2, T / 2, -T / 2, T / 2, 0.0, P.BASE_H)
    cuts = geo.magnet_cutters(T, T)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")

    xs, ys, top = _dirt_top(seed)
    body = union([body, _heightfield_solid(xs, ys, top, P.BASE_H - 0.6)],
                 engine="manifold")

    rng = np.random.default_rng(seed + 31)
    clods = []
    for _ in range(P.DIRT_EXTRA_CLODS):
        r = rng.uniform(*P.DIRT_EXTRA_CLOD_R)
        cx = rng.uniform(-T / 2, T / 2)
        cy = rng.uniform(-T / 2, T / 2)
        if _near_corner(cx, cy, T):
            continue
        sy = rng.uniform(0.80, 1.20)
        sz = rng.uniform(0.30, 0.42)
        for wx, wy in _wrap_copies(cx, cy, r, T):
            s = trimesh.creation.icosphere(subdivisions=1, radius=r)
            s.apply_scale([1.0, sy, sz])
            s.apply_translation([wx, wy, P.BASE_H + 0.12])
            clods.append(s)

    crumbs = []
    n = max(3, int(round(P.DIRT_CRUMBS ** 0.5)))
    for cx, cy in _jitter_grid(T, n, rng, jitter=0.42):
        r = rng.uniform(*P.DIRT_CRUMB_R)
        sy = rng.uniform(0.75, 1.25)
        sz = rng.uniform(0.35, 0.55)
        for wx, wy in _wrap_copies(cx, cy, r, T):
            s = trimesh.creation.icosphere(subdivisions=0, radius=r)
            s.apply_scale([1.0, sy, sz])
            s.apply_translation([wx, wy, P.BASE_H + 0.10])
            crumbs.append(s)

    stones = []
    for _ in range(8):
        r = rng.uniform(1.8, 2.8)
        cx = rng.uniform(-T / 2, T / 2)
        cy = rng.uniform(-T / 2, T / 2)
        if _near_corner(cx, cy, T):
            continue
        sy = rng.uniform(0.80, 1.20)
        sz = rng.uniform(0.30, 0.40)
        for wx, wy in _wrap_copies(cx, cy, r, T):
            s = trimesh.creation.icosphere(subdivisions=0, radius=r)
            s.apply_scale([1.0, sy, sz])
            s.apply_translation([wx, wy, P.BASE_H + 0.45])
            stones.append(s)

    body = union([body] + clods + crumbs + stones, engine="manifold")
    body = intersection([body, geo.box(-T / 2, T / 2, -T / 2, T / 2, 0, 20)],
                        engine="manifold")
    return _tile_border(body, P.BASE_H + 0.06, 1.5)


# ------------------------------------------------------------------ moss tile
def floor_moss(seed: int = 1) -> trimesh.Trimesh:
    """Standard flagstone tile with wrapped moss cushions in joints and patches."""
    T = P.TILE
    body = geo.floor_tile()
    parts = [body]
    rng = np.random.default_rng(seed)

    step = P.MOSS_TILE_SPACING
    coords = np.arange(-T / 2 + 3.0, T / 2 - 2.5, step)
    cells = max(len(coords) ** 2, 1)
    prob = min(0.80, 1.5 * P.MOSS_TILE_CLUMPS / cells)
    centers = [(x + rng.uniform(-1.8, 1.8), y + rng.uniform(-1.8, 1.8))
               for x in coords for y in coords if rng.random() < prob]

    # extra cushions along the two horizontal flagstone joints
    edges = np.linspace(-T / 2, T / 2, 4)
    for yj in edges[1:3]:
        for x in np.arange(-T / 2 + 3, T / 2 - 2, 3.5):
            centers.append((x + rng.uniform(-0.8, 0.8), yj + rng.uniform(-0.6, 0.6)))

    for cx, cy in centers:
        if _near_corner(cx, cy, T):
            continue
        r = rng.uniform(*P.MOSS_TILE_R)
        sy = rng.uniform(0.80, 1.20)
        for wx, wy in _wrap_copies(cx, cy, r, T):
            s = trimesh.creation.icosphere(subdivisions=1, radius=r)
            s.apply_scale([1.0, sy, P.MOSS_TILE_SQUASH])
            s.apply_translation([wx, wy, P.BASE_H - 0.45])
            parts.append(s)

    body = union(parts, engine="manifold")
    body = intersection([body, geo.box(-T / 2, T / 2, -T / 2, T / 2, 0, 20)],
                        engine="manifold")
    body = _largest_body(body)
    return _tile_border(body, P.BASE_H + 0.05, 1.5)


# ---------------------------------------------------------------- maple tile
def _maple_poly(cx, cy, r, ang, variant=0.0):
    """Broad five-lobed, serrated maple leaf with a visible stem.

    Central pentagon + five palmate lobes (serrated side points) + stem, unioned
    so the outline is always simple. `variant` jitters lobe angles/radii.
    """
    ca, sa = math.cos(ang), math.sin(ang)

    def xf(x, y):
        return cx + ca * x - sa * y, cy + sa * x + ca * y

    base = [xf(0.50 * r * math.cos(math.radians(a)),
               0.50 * r * math.sin(math.radians(a)))
            for a in (18, 90, 162, 234, 306)]
    parts = [Polygon(base)]                         # central palmate body

    # one broad maple lobe: wide base -> serrations -> flat tip -> back
    edge = ((0.30, -0.55), (0.55, -0.48), (0.70, -0.38),
            (0.85, -0.25), (0.95, -0.14), (1.00, -0.06),
            (1.00, 0.06), (0.95, 0.14), (0.85, 0.25),
            (0.70, 0.38), (0.55, 0.48), (0.30, 0.55))
    for k, (a_deg, rr) in enumerate(((306, 0.85), (18, 0.95), (90, 1.05),
                                     (162, 0.95), (234, 0.85))):
        a = math.radians(a_deg + 5.0 * math.sin(variant + 1.7 * k))
        rr = rr * (1.0 + 0.10 * math.sin(variant + 2.3 * k))
        pts = [xf(r * rr * rad * math.cos(a + da),
                  r * rr * rad * math.sin(a + da)) for rad, da in edge]
        parts.append(Polygon(pts))

    stem = Polygon([xf(x, y) for x, y in
                    ((-0.08 * r, -0.30 * r), (0.08 * r, -0.30 * r),
                     (0.08 * r, -1.10 * r), (-0.08 * r, -1.10 * r))])
    parts.append(stem)
    out = unary_union(parts)
    if out.geom_type == "MultiPolygon":
        out = max(out.geoms, key=lambda g: g.area)
    return out


def _maple_veins(cx, cy, r, ang, ztop):
    """Raised midrib + four laterals; six-sided 0.6 mm veins."""
    ca, sa = math.cos(ang), math.sin(ang)

    def xf(x, y):
        return cx + ca * x - sa * y, cy + sa * x + ca * y

    bx, by = xf(0.0, -0.20 * r)
    tips = [(0.0, 0.95 * r)]
    for a_deg, rr in ((18, 0.85), (162, 0.85), (306, 0.78), (234, 0.78)):
        a = math.radians(a_deg)
        tips.append((r * rr * math.cos(a), r * rr * math.sin(a)))

    out = []
    for tx, ty in tips:
        ex, ey = xf(tx, ty)
        dx, dy = ex - bx, ey - by
        length = math.hypot(dx, dy)
        if length < 0.5:
            continue
        v = trimesh.creation.cylinder(radius=0.45, height=length, sections=6)
        v.apply_transform(trimesh.geometry.align_vectors(
            [0, 0, 1], [dx / length, dy / length, 0.0]))
        v.apply_translation([(bx + ex) / 2, (by + ey) / 2, ztop + 0.05])
        out.append(v)
    return out


def floor_maple(seed: int = 1) -> trimesh.Trimesh:
    """Standard 2x2 tile covered entirely by overlapping maple leaves.

    A leaf-coloured mat fills the tile; a large underlayer, a top layer and a
    small fill layer cover every part of it, so no stone or soil shows through.
    Leaf veins are raised 0.6 mm geometry; the material only tints the relief.
    """
    T = P.TILE
    body = geo.box(-T / 2, T / 2, -T / 2, T / 2, 0.0, P.BASE_H)
    cuts = geo.magnet_cutters(T, T)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")
    body = union([body, geo.box(-T / 2, T / 2, -T / 2, T / 2,
                                P.BASE_H, P.BASE_H + P.MAPLE_MAT_H)],
                 engine="manifold")

    rng = np.random.default_rng(seed)
    parts = [body]
    layers = ((P.MAPLE_UNDER, P.MAPLE_UNDER_R, P.BASE_H),
              (P.MAPLE_TOP, P.MAPLE_TOP_R, P.BASE_H + P.MAPLE_T),
              (P.MAPLE_SMALL, P.MAPLE_SMALL_R, P.BASE_H + P.MAPLE_T))
    for count, rrange, z0 in layers:
        if count <= 1:
            continue
        n = max(2, int(math.ceil(count ** 0.5)))
        for cx, cy in _jitter_grid(T, n, rng):
            r = rng.uniform(*rrange)
            ang = rng.uniform(0, 2 * np.pi)
            variant = rng.uniform(0, 2 * np.pi)
            for wx, wy in _wrap_copies(cx, cy, r, T):
                leaf = trimesh.creation.extrude_polygon(
                    _maple_poly(wx, wy, r, ang, variant), height=P.MAPLE_T)
                leaf.apply_translation([0, 0, z0])
                parts.append(leaf)
                parts += _maple_veins(wx, wy, r, ang, z0 + P.MAPLE_T)

    # large focal leaves at the same height: broad silhouettes + visible stems
    for cx, cy in _jitter_grid(T, 2, rng, jitter=0.45):
        r = rng.uniform(*P.MAPLE_FOCAL_R)
        ang = rng.uniform(0, 2 * np.pi)
        variant = rng.uniform(0, 2 * np.pi)
        for wx, wy in _wrap_copies(cx, cy, r, T):
            leaf = trimesh.creation.extrude_polygon(
                _maple_poly(wx, wy, r, ang, variant), height=P.MAPLE_T)
            leaf.apply_translation([0, 0, P.BASE_H + P.MAPLE_T])
            parts.append(leaf)
            parts += _maple_veins(wx, wy, r, ang, P.BASE_H + 2 * P.MAPLE_T)

    body = union(parts, engine="manifold")
    body = intersection([body, geo.box(-T / 2, T / 2, -T / 2, T / 2, 0, 20)],
                        engine="manifold")
    body = _largest_body(body)
    return _tile_border(body, P.BASE_H + P.MAPLE_MAT_H, 1.5)


# ---------------------------------------------------------------- gravel tile
def floor_gravel(seed: int = 1) -> trimesh.Trimesh:
    """Standard soil tile with a periodic dirt surface and embedded pebbles."""
    T = P.TILE
    body = geo.box(-T / 2, T / 2, -T / 2, T / 2, 0.0, P.BASE_H)
    cuts = geo.magnet_cutters(T, T)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")

    xs, ys, top = _dirt_top(seed + 5)
    body = union([body, _heightfield_solid(xs, ys, top, P.BASE_H - 0.6)],
                 engine="manifold")

    rng = np.random.default_rng(seed + 17)
    parts = [body]
    for _ in range(P.GRAVEL_TILE_COUNT):
        r = rng.uniform(*P.GRAVEL_TILE_R)
        cx = rng.uniform(-T / 2, T / 2)
        cy = rng.uniform(-T / 2, T / 2)
        if _near_corner(cx, cy, T):
            continue
        sy = rng.uniform(0.75, 1.15)
        for wx, wy in _wrap_copies(cx, cy, r, T):
            s = trimesh.creation.icosphere(subdivisions=0, radius=r)
            s.apply_scale([1.0, sy, 0.55])
            s.apply_translation([wx, wy, P.BASE_H + 0.25])
            parts.append(s)

    body = union(parts, engine="manifold")
    body = intersection([body, geo.box(-T / 2, T / 2, -T / 2, T / 2, 0, 20)],
                        engine="manifold")
    return _tile_border(body, P.BASE_H + 0.06, 1.5)
