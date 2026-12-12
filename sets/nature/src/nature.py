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

import bases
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
    """Fleshy, ribbed leaf clump on a flared root plug with a 2.6 mm socket.

    The blind read of the old version was "crystal shards": knife tips on flat
    faceted blades.  The rework blunts and widens every tip (>=0.6 mm), gives
    each leaf a raised midrib on both faces, and flares the root into the base.
    """
    rng = np.random.default_rng(seed)
    base = trimesh.creation.revolve(
        np.array([[0.0, 0.0],
                  [P.TUFT_BASE_R * 1.15, 0.0],
                  [P.TUFT_BASE_R * 1.05, P.TUFT_BASE_H * 0.55],
                  [P.TUFT_BASE_R * 0.92, P.TUFT_BASE_H],
                  [0.0, P.TUFT_BASE_H]]), sections=28, cap=True)
    parts = [base]
    for _ in range(P.TUFT_BLADES):
        h = rng.uniform(5.0, 8.0)
        w0, tw, t = P.TUFT_BLADE_W0, P.TUFT_BLADE_TIP, P.TUFT_BLADE_T
        # lanceolate leaf outline (widest mid-blade, rounded tip), not a rectangle
        zs = np.linspace(0.0, h * 0.97, 9)
        u = zs / (h * 0.97)
        ws = (w0 / 2) * (0.35 + 0.65 * np.sin(np.pi * u) ** 0.65)
        ws[0] = w0 / 2
        ws[-1] = tw / 2
        pts = [(-ws[i], zs[i]) for i in range(len(zs))]
        pts += [(ws[i], zs[i]) for i in range(len(zs) - 1, -1, -1)]
        blade = geo.prism_xz(pts, -t / 2, t / 2)
        # round midrib on both faces (a cylinder, not a rectangular strip)
        for side in (1, -1):
            rib = trimesh.creation.cylinder(
                radius=0.22, height=h * 0.86, sections=8)
            rib.apply_translation(
                [0.0, side * (t / 2 + 0.10), 0.4 + h * 0.43])
            blade = union([blade, rib], engine="manifold")
        v = blade.vertices.copy()
        v[:, 0] += 0.30 * np.sin(np.pi * np.clip(
            (v[:, 2] - 0.4) / (h * 0.9), 0.0, 1.0))
        blade.vertices = v
        blade.apply_transform(trimesh.transformations.rotation_matrix(
            rng.uniform(*P.TUFT_SPLAY), [0, 1, 0]))
        blade.apply_transform(trimesh.transformations.rotation_matrix(
            rng.uniform(0, 2 * np.pi), [0, 0, 1]))
        blade.apply_translation([rng.uniform(-1.30, 1.30),
                                 rng.uniform(-1.30, 1.30), 0.55])
        parts.append(blade)
    body = union(parts, engine="manifold")
    socket = geo.cyl(P.TUFT_SOCKET_D / 2, -0.1, P.TUFT_SOCKET_DEPTH,
                     sections=20)
    body = difference([body, socket], engine="manifold")
    return _largest_body(body)


# --------------------------------------------------------------------- bush
def bush(seed: int = 1) -> trimesh.Trimesh:
    """A fused, lobed shrub on a solid root mound (no neck, no crease seams)."""
    R, H = P.BUSH_R, P.BUSH_H
    rng = np.random.default_rng(seed)

    core = trimesh.creation.icosphere(subdivisions=3, radius=R * 0.44)
    core.apply_scale([1.0, 1.0, 0.80])
    core.apply_translation([0, 0, H * 0.34])
    parts = [core]
    for k in range(P.BUSH_LOBES):
        a = 2 * np.pi * k / P.BUSH_LOBES + rng.uniform(-0.25, 0.25)
        rr = R * rng.uniform(0.25, 0.58)
        z = H * rng.uniform(0.28, 0.80)
        r = R * rng.uniform(0.25, 0.42)
        s = trimesh.creation.icosphere(subdivisions=3, radius=r)
        s.apply_scale([rng.uniform(0.90, 1.18),
                       rng.uniform(0.80, 1.22),
                       rng.uniform(0.58, 1.00)])
        s.apply_translation([rr * math.cos(a), rr * math.sin(a), z])
        parts.append(s)

    # flattened crown clusters give a leafy top, not a cauliflower head
    for k in range(5):
        a = 2 * np.pi * k / 5 + 0.4
        rr = R * rng.uniform(0.18, 0.46)
        z = H * rng.uniform(0.62, 0.88)
        s = trimesh.creation.icosphere(
            subdivisions=3, radius=R * rng.uniform(0.18, 0.28))
        s.apply_scale([1.0, 0.72, 0.38])
        s.apply_translation([rr * math.cos(a), rr * math.sin(a), z])
        parts.append(s)

    m = union(parts, engine="manifold")
    m = _displace(m, amp=0.34, freq=0.36, seed=seed)
    m = trimesh.smoothing.filter_taubin(
        m, lamb=0.5, nu=0.53, iterations=P.BUSH_SMOOTH)
    m = _displace(m, amp=0.14, freq=1.55, seed=seed + 3.0)
    m = _clip_bottom(m, 0.0, H + 3, R + 5)

    # a solid, ~40 deg root mound replaces the thin disc and the neck undercut
    skirt = trimesh.creation.revolve(
        np.array([[0.0, 0.0],
                  [R * 0.58, 0.0],
                  [R * 0.58, 0.8],
                  [R * P.BUSH_SKIRT_R, H * P.BUSH_SKIRT_H * 0.7],
                  [R * P.BUSH_SKIRT_R, H * P.BUSH_SKIRT_H],
                  [0.0, H * P.BUSH_SKIRT_H]]), sections=36, cap=True)
    return union([m, skirt], engine="manifold")


# ---------------------------------------------------------------------- log
def log(seed: int = 1) -> trimesh.Trimesh:
    """Half-log with a flat bed, taper, slight bow, bark grooves and a broken end."""
    L, r = P.LOG_L, P.LOG_R
    rng = np.random.default_rng(seed)
    body = trimesh.creation.cylinder(radius=r, height=L, sections=64)
    body.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    # full round log (a half-cylinder reads as a boat hull); small flat chord bed
    body.apply_translation([0, 0, r])
    body = _clip_bottom(body, 0.8, 2 * r + 2, L)
    body.apply_translation([0, 0, -0.8])
    # irregular bark (not full-length machined flutes), then re-flatten the bed
    body = _displace(body, amp=0.35, freq=0.80, seed=seed)
    body = _displace(body, amp=0.20, freq=2.60, seed=seed + 2.0)
    body = _clip_bottom(body, 0.0, 2 * r + 2, L)

    cuts = []
    # jagged, splintered +X break instead of the old machined slot
    for k in range(2):
        g = trimesh.creation.box(extents=[rng.uniform(2.5, 4.5),
                                         rng.uniform(1.8, 3.0),
                                         rng.uniform(1.8, 3.0)])
        g.apply_transform(trimesh.transformations.rotation_matrix(
            rng.uniform(-0.5, 0.5), [0, 1, 0]))
        g.apply_transform(trimesh.transformations.rotation_matrix(
            rng.uniform(-0.5, 0.5), [1, 0, 0]))
        g.apply_translation([L / 2 + rng.uniform(0.4, 1.8),
                             rng.uniform(-2.4, 2.4),
                             rng.uniform(1.0, 2.9)])
        cuts.append(g)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")

    knot = trimesh.creation.icosphere(subdivisions=1, radius=1.2)
    knot.apply_scale([1.0, 1.0, 0.55])
    knot.apply_translation([L * 0.12, r * 0.55,
                            r + math.sqrt(max(r * r - (r * 0.55) ** 2, 0.0))
                            - 0.4])
    body = union([body, knot], engine="manifold")

    def _broken_branch(base, direction, length, rad):
        dd = np.array(direction, float)
        dd /= np.linalg.norm(dd)
        br = trimesh.creation.cylinder(radius=1.0, height=length, sections=14)
        v = br.vertices.copy()
        t = (v[:, 2] + length / 2) / length
        rr = rad * (1.0 - t) + 0.55 * t
        v[:, 0] *= rr
        v[:, 1] *= rr
        br.vertices = v
        br.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], dd))
        br.apply_translation(np.array(base, float) + dd * length / 2)
        tip = np.array(base, float) + dd * length
        for a, off in ((0.55, (0.0, 0.0, 0.0)), (-0.45, (0.25, 0.2, 0.0))):
            cut = trimesh.creation.box(
                extents=[rad * 1.3, rad * 1.3, rad * 1.3])
            cut.apply_transform(trimesh.transformations.rotation_matrix(
                a, [0, 1, 0]))
            cut.apply_transform(trimesh.transformations.rotation_matrix(
                0.4, [1, 0, 0]))
            cut.apply_translation(tip + np.array(off))
            br = difference([br, cut], engine="manifold")
        return _largest_body(br)

    # four short broken branches rooted on the visible log surface
    stubs = [
        _broken_branch((-L * 0.28, 0.0, r + 4.2), (0.45, 0.20, 0.80),
                       5.0, 1.2),
        _broken_branch((-L * 0.10, -3.8, r + 1.5), (-0.35, -0.70, 0.60),
                       4.5, 1.0),
        _broken_branch((L * 0.12, 3.6, r + 1.8), (0.20, 0.70, 0.60),
                       4.8, 1.1),
        _broken_branch((L * 0.30, -2.0, r + 3.5), (-0.20, -0.40, 0.80),
                       4.0, 0.9),
    ]

    moss = []
    for mx, my, mr in ((L * 0.02, 1.2, 1.8), (L * 0.32, -1.5, 1.3)):
        s = trimesh.creation.icosphere(subdivisions=1, radius=mr)
        s.apply_scale([1.0, 0.80, 0.22])
        s.apply_translation([mx, my,
                             r + math.sqrt(max(r * r - my * my, 0.0)) - 0.3])
        moss.append(s)

    result = union([body] + stubs + moss, engine="manifold")
    result = _clip_bottom(result, 0.0, 2 * r + 2, L + 4)
    return _largest_body(result)


# --------------------------------------------------------------------- tree
def tree_trunk(seed: int = 1) -> trimesh.Trimesh:
    """Organic trunk: round root flare, buttresses, tapered limbs, burl crown.

    The old version used a square frustum root and uniform cylinder limbs with
    ball tips; the blind read it as a coat rack / candelabrum.  The rework
    rounds the root, tapers the limbs to blunt broken tips, adds root fins and
    bark, and hides the canopy peg in an irregular burl crown.
    """
    H, r = P.TREE_TRUNK_H, P.TREE_TRUNK_R
    root = trimesh.creation.revolve(
        np.array([[0.0, 0.0],
                  [P.TREE_ROOT_D / 2, 0.0],
                  [P.TREE_ROOT_D / 2 * 0.84, P.TREE_ROOT_H * 0.55],
                  [r * 1.12, P.TREE_ROOT_H],
                  [0.0, P.TREE_ROOT_H]]), sections=36, cap=True)
    trunk_h = H - (P.TREE_ROOT_H - 0.2)
    trunk = trimesh.creation.cylinder(radius=1.0, height=trunk_h, sections=28)
    v = trunk.vertices.copy()
    tt = (v[:, 2] + trunk_h / 2) / trunk_h
    rad = r * 1.12 * (1.0 - tt) + r * 0.78 * tt
    v[:, 0] *= rad
    v[:, 1] *= rad
    trunk.vertices = v
    trunk.apply_translation([0, 0, P.TREE_ROOT_H - 0.2 + trunk_h / 2])
    parts = [root, trunk]

    # root buttresses: irregular triangular fins that blend trunk into ground
    for k in range(P.TREE_ROOT_BUTTRESS):
        a = 2 * np.pi * k / P.TREE_ROOT_BUTTRESS + 0.25 + 0.08 * k
        reach = P.TREE_ROOT_D / 2 * (0.86 + 0.10 * (k % 2))
        top = P.TREE_ROOT_H * (0.80 + 0.12 * (k % 3))
        fin = geo.prism_xz([(r * 0.70, 0.0), (reach, 0.0),
                            (r * 1.10, top)], -0.6, 0.6)
        fin.apply_transform(
            trimesh.transformations.rotation_matrix(a, [0, 0, 1]))
        parts.append(fin)

    for k in range(3):
        a = 2 * np.pi * k / 3 + 0.35
        tilt = 0.48 + 0.11 * k
        d = np.array([math.cos(a) * math.sin(tilt),
                      math.sin(a) * math.sin(tilt), math.cos(tilt)])
        base = np.array([math.cos(a) * r * 0.55,
                         math.sin(a) * r * 0.55, H * (0.56 + 0.10 * k)])
        L = P.TREE_BRANCH_L * (1.0 - 0.10 * k)
        mid = base + d * L / 2
        br = trimesh.creation.cylinder(radius=1.0, height=L, sections=14)
        v = br.vertices.copy()
        t = (v[:, 2] + L / 2) / L
        rad = P.TREE_BRANCH_R * (1.0 - t) + P.TREE_BRANCH_R_TIP * t
        v[:, 0] *= rad
        v[:, 1] *= rad
        br.vertices = v
        br.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], d))
        br.apply_translation(mid)
        parts.append(br)
        knuckle = trimesh.creation.icosphere(
            subdivisions=1, radius=P.TREE_BRANCH_R * 1.35)
        knuckle.apply_translation(base)
        parts.append(knuckle)

        # a forked twig at each branch tip (tree, not a coat hook)
        tip = base + d * L
        td = d + np.array([math.cos(a) * 0.55, math.sin(a) * 0.55, 0.35])
        td /= np.linalg.norm(td)
        tw = trimesh.creation.cylinder(radius=1.0, height=3.2, sections=8)
        v = tw.vertices.copy()
        t = (v[:, 2] + 3.2 / 2) / 3.2
        rr = 0.45 * (1.0 - t) + 0.30 * t
        v[:, 0] *= rr
        v[:, 1] *= rr
        tw.vertices = v
        tw.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], td))
        tw.apply_translation(tip + td * 1.0)
        parts.append(tw)

    # a few leaf-bearing twigs under the canopy seat: unmistakably a tree
    for k in range(4):
        a = 2 * np.pi * k / 4 + 0.30
        base = np.array([math.cos(a) * r * 0.75,
                         math.sin(a) * r * 0.75, H - 8.0])
        dt = np.array([math.cos(a) * math.sin(0.78),
                       math.sin(a) * math.sin(0.78), math.cos(0.78)])
        tw = trimesh.creation.cylinder(radius=1.0, height=6.0, sections=8)
        v = tw.vertices.copy()
        t = (v[:, 2] + 3.0) / 6.0
        rr = 0.55 * (1.0 - t) + 0.30 * t
        v[:, 0] *= rr
        v[:, 1] *= rr
        tw.vertices = v
        tw.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], dt))
        tw.apply_translation(base + dt * 3.0)
        parts.append(tw)

    body = union(parts, engine="manifold")

    # vertical bark grooves, varied widths/heights so they read as bark
    cuts = []
    for a, w, top in ((0.4, 0.9, H - 7), (1.2, 0.7, H - 10),
                      (1.9, 0.9, H - 6), (2.7, 0.7, H - 11),
                      (3.6, 0.9, H - 7), (5.0, 0.8, H - 9)):
        g = trimesh.creation.box(extents=[w, w, top])
        g.apply_transform(trimesh.transformations.rotation_matrix(a, [0, 0, 1]))
        g.apply_translation([r * math.cos(a), r * math.sin(a), top / 2 + 2])
        cuts.append(g)
    body = difference([body, union(cuts, engine="manifold")], engine="manifold")

    peg = geo.cyl(P.TREE_PEG_D / 2, H - 0.2, H + P.TREE_PEG_H, sections=20)
    return _largest_body(union([body, peg], engine="manifold"))


def tree_canopy(seed: int = 1) -> trimesh.Trimesh:
    """Tiered conifer with a monotonic, self-supporting profile and a socket.

    The old tiers stepped outward, producing planar branch fins and >45 deg
    undercuts.  The rework keeps a decreasing radius, reduces the lobe
    amplitude, cuts shallow horizontal tier grooves instead of ledges, and
    blunts the apex.
    """
    R, H = P.TREE_CANOPY_R, P.TREE_CANOPY_H
    prof = np.array([
        [0.0, 0.0], [R, 0.0],
        [R * 0.93, H * 0.08], [R * 0.86, H * 0.16], [R * 0.80, H * 0.24],
        [R * 0.72, H * 0.34], [R * 0.66, H * 0.44],
        [R * 0.56, H * 0.54], [R * 0.50, H * 0.64],
        [R * 0.38, H * 0.74], [R * 0.32, H * 0.84],
        [R * 0.20, H * 0.92], [1.6, H], [0.0, H],
    ])
    m = trimesh.creation.revolve(prof, sections=56, cap=True)
    v = m.vertices.copy()
    th = np.arctan2(v[:, 1], v[:, 0])
    rr = np.hypot(v[:, 0], v[:, 1])
    z = v[:, 2]
    n = (0.5 + 0.20 * np.sin(3.0 * th + 0.22 * z + seed)
         + 0.10 * np.sin(7.0 * th - 0.37 * z + 2.0 * seed)
         + 0.05 * np.sin(13.0 * th + 0.55 * z + 3.0 * seed))
    scale = 1.0 + 0.10 * (n - 0.5) * 2.0
    v[:, 0] = np.cos(th) * rr * scale
    v[:, 1] = np.sin(th) * rr * scale
    m.vertices = v
    m = _displace(m, amp=0.16, freq=1.25, seed=seed + 5.0)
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


def _near_edge(cx, cy, T, margin=2.2):
    h = T / 2
    return max(abs(cx), abs(cy)) > h - margin


def _near_corner(cx, cy, T, margin=7.5):
    h = T / 2
    return min(math.hypot(cx - sx * h, cy - sy * h)
               for sx in (-1, 1) for sy in (-1, 1)) < margin


# ------------------------------------------------- battle-grid divisions (R7.15)
def grid_lines(T=P.TILE):
    """Interior 25.4 mm battle-grid line coordinates that cross a T-sized tile."""
    n = int(round(T / P.GRID))
    return [k * P.GRID for k in range(-(n // 2) + 1, n // 2)]


def _on_grid(cx, cy, margin, T=P.TILE):
    """True when a point is within `margin` of a battle-grid line.

    Scatter (clods, crumbs, stones, pebbles) is kept off the channel so the
    division cannot be filled in by the texture it is cut through (R7.15).
    """
    return (any(abs(cx - g) < margin for g in grid_lines(T))
            or any(abs(cy - g) < margin for g in grid_lines(T)))


def _grid_sink(X, Y, depth, T=P.TILE):
    """A shallow, flat-bottomed channel along every battle-grid line (R7.15).

    Added into a heightfield instead of cut with a box: the channel follows the
    local ground, so the panes either side keep their own height and the tile's
    texture survives (a flat cut would plane the soil down to one level).
    """
    half = P.GRID_CHANNEL_W / 2.0

    def prof(c):
        d = np.abs(np.asarray(c) - np.round(np.asarray(c) / P.GRID) * P.GRID)
        t = np.clip((d - (half - 0.4)) / 0.8, 0.0, 1.0)
        return depth * (1.0 - t * t * (3.0 - 2.0 * t))

    return np.maximum(prof(X), prof(Y))


def _largest_body(m):
    """Drop tiny boolean slivers; keep the printable body."""
    parts = m.split(only_watertight=False)
    if len(parts) <= 1:
        return m
    return max(parts, key=lambda b: abs(float(b.volume)))


def _tile_border(m, z, width=1.5, size=P.TILE):
    """Flatten a clean border ring so the tile edge butts cleanly."""
    T = size
    outer = geo.box(-T / 2, T / 2, -T / 2, T / 2, z, 20.0)
    inner = geo.box(-T / 2 + width, T / 2 - width,
                    -T / 2 + width, T / 2 - width, z, 20.0)
    cutter = difference([outer, inner], engine="manifold")
    return difference([m, cutter], engine="manifold")


def _mount_surface(decorated, h, plate=None):
    """Glue a decorated top onto the surface plate its declared height leaves.

    A nature floor is a SURFACE, not a tile: the connector lives in `base_floor`
    and the surface is only the ground cover (docs/OPENFORGE-SPEC.md). The
    decoration is authored in a local frame whose z = 0 is the TOP OF THE PLATE,
    so the plate is whatever the declared height leaves under it and the painted
    top lands exactly on `BASE_H + h`. The plate is the same pair every styled
    floor uses (`geo.surface_body`): a rim inset `LOCATE_CLEAR` from the 50.8
    footprint so neighbours never fight at the seam, and a skirt that drops into
    the hollow base's 23.4 mm well to locate it. A plate thinner than
    `NATURE_PLATE_MIN` is a build error, never a silently thin skin (R1.1).
    `plate` overrides the plain plate with an already-carved one of the same
    height (the moss floor's flagstones).
    """
    top = float(decorated.bounds[1][2])
    plate_h = h - top
    if plate_h < P.NATURE_PLATE_MIN:
        raise ValueError(
            f"nature surface: declared height {h:.2f} mm leaves {plate_h:.2f} mm "
            f"of plate under {top:.2f} mm of relief (R1.1 wants "
            f"{P.NATURE_PLATE_MIN:.2f})")
    rim = P.TILE - 2 * P.LOCATE_CLEAR
    dec = intersection(
        [decorated,
         geo.box(-rim / 2, rim / 2, -rim / 2, rim / 2, -200.0, 200.0)],
        engine="manifold")
    dec.apply_translation([0.0, 0.0, P.BASE_H + plate_h])
    # nothing may hang below the surface underside: that is the base's socket
    # band, and the connector must stay clear of the texture (R2.2)
    dec = intersection([dec, geo.box(-200.0, 200.0, -200.0, 200.0,
                                     P.BASE_H, 200.0)], engine="manifold")
    body = geo.surface_body(P.TILE, P.TILE, plate_h) if plate is None else plate
    return union([body, dec], engine="manifold")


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


def _dirt_relief(seed, relief_scale=1.0):
    """Periodic soil heightfield in the SURFACE frame (z = 0 is the plate top).

    Returns `(xs, ys, h)` with `h` the soil height above the plate. `relief_scale`
    flattens the soil without flattening the battle-grid channel (R7.15).
    """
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

    h = np.clip(h, 0.06, 1.00) * relief_scale
    # the battle-grid channel (R7.15): lift the field by the sink, then subtract
    # the channel, so the channel floor is exactly the field's own floor and the
    # panes keep their relief. Scatter lifts with the field (floor_dirt adds
    # NATURE_GRID_SINK), so clods/crumbs/stones stay the peaks they were.
    h = h + P.NATURE_GRID_SINK - _grid_sink(X, Y, P.NATURE_GRID_SINK)
    return xs, xs, h


# ------------------------------------------------------------------ dirt tile
def _clear_sockets(body, size=(P.TILE, P.TILE)):
    """Re-open the flex sockets after a texture pass.

    Retired with the one-piece nature tiles: the connector lives in
    `base_floor` now and a floor SURFACE has no socket to flood
    (docs/OPENFORGE-SPEC.md). Kept only while a part still unions its own bed;
    delete when the last floor is converted.
    """
    cuts = geo.flex_sockets(size, height=40.0)
    body = trimesh.boolean.difference(
        [body, trimesh.boolean.union(cuts, engine="manifold")], engine="manifold")
    # the texture that bridged the pocket becomes a floating lid: drop it
    return _largest_body(body)


def floor_dirt(seed: int = 1) -> trimesh.Trimesh:
    """2x2 loose-soil floor SURFACE on `base_floor`: heightfield, clods, crumbs.

    The connector is in the base (docs/OPENFORGE-SPEC.md); the surface is the
    soil bed on a solid plate, with a flat margin. No pegs, pads, flock pits or
    long crack cuts: a usable dirt floor."""
    T = P.TILE
    rim = T - 2 * P.LOCATE_CLEAR

    xs, ys, relief = _dirt_relief(seed)
    body = _heightfield_solid(xs, ys, relief, -0.5)

    rng = np.random.default_rng(seed + 31)
    clods = []
    for _ in range(P.DIRT_EXTRA_CLODS):
        r = rng.uniform(*P.DIRT_EXTRA_CLOD_R)
        cx = rng.uniform(-T / 2, T / 2)
        cy = rng.uniform(-T / 2, T / 2)
        if (_near_corner(cx, cy, T) or _near_edge(cx, cy, T, P.DIRT_EDGE_KEEPOUT)
                or _on_grid(cx, cy, r + P.GRID_CHANNEL_W)):
            continue
        sy = rng.uniform(0.80, 1.20)
        sz = rng.uniform(0.30, 0.42)
        for wx, wy in _wrap_copies(cx, cy, r, T):
            s = trimesh.creation.icosphere(subdivisions=1, radius=r)
            s.apply_scale([1.0, sy, sz])
            s.apply_translation([wx, wy, P.NATURE_GRID_SINK + 0.12])
            clods.append(s)

    crumbs = []
    n = max(3, int(round(P.DIRT_CRUMBS ** 0.5)))
    for cx, cy in _jitter_grid(T, n, rng, jitter=0.42):
        r = rng.uniform(*P.DIRT_CRUMB_R)
        if (_near_edge(cx, cy, T, P.DIRT_EDGE_KEEPOUT)
                or _on_grid(cx, cy, r + P.GRID_CHANNEL_W)):
            continue
        sy = rng.uniform(0.75, 1.25)
        sz = rng.uniform(0.35, 0.55)
        for wx, wy in _wrap_copies(cx, cy, r, T):
            s = trimesh.creation.icosphere(subdivisions=0, radius=r)
            s.apply_scale([1.0, sy, sz])
            s.apply_translation([wx, wy, P.NATURE_GRID_SINK + 0.10])
            crumbs.append(s)

    stones = []
    for _ in range(8):
        r = rng.uniform(1.8, 2.8)
        cx = rng.uniform(-T / 2, T / 2)
        cy = rng.uniform(-T / 2, T / 2)
        if (_near_corner(cx, cy, T) or _near_edge(cx, cy, T, P.DIRT_EDGE_KEEPOUT)
                or _on_grid(cx, cy, r + P.GRID_CHANNEL_W)):
            continue
        sy = rng.uniform(0.80, 1.20)
        sz = rng.uniform(0.30, 0.40)
        for wx, wy in _wrap_copies(cx, cy, r, T):
            s = trimesh.creation.icosphere(subdivisions=1, radius=r)
            s.apply_scale([1.0, sy, 0.45])
            s.apply_translation([wx, wy, P.NATURE_GRID_SINK + 0.20])
            stones.append(s)

    body = union([body] + clods + crumbs + stones, engine="manifold")
    body = intersection([body, geo.box(-rim / 2, rim / 2, -rim / 2, rim / 2,
                                       -20, 20)], engine="manifold")
    return _mount_surface(_tile_border(body, 0.06, 1.5, size=rim),
                          P.NATURE_DIRT_H)


# ------------------------------------------------------------------ moss tile
def _moss_carpet(centers, seed):
    """Fuse the patch centres into one continuous, lobed moss mat.

    The old separate squashed spheres read as pebbles; a single metaball mass
    with a fine irregular top reads as moss/lichen. The field is evaluated with
    a margin and periodic copies so repeated tiles meet at the same surface.

    Authored in the SURFACE frame: z = 0 is the stone top, so the mat embeds
    MOSS_MAT_EMBED into the flagstones and mounds above them by its own height.
    """
    T = P.TILE
    pitch = P.MOSS_PITCH
    x0 = -T / 2 - P.MOSS_MARGIN
    span = T + 2 * P.MOSS_MARGIN
    n = int(math.ceil(span / pitch)) + 1
    nz = int(math.ceil(P.MOSS_MAT_H / pitch)) + 1
    z0 = -P.MOSS_FIELD_DZ
    rng = np.random.default_rng(seed + 41)
    blobs = []
    limit = T / 2 + P.MOSS_MARGIN + 6.0
    for cx, cy in centers:
        for dx in (-T, 0.0, T):
            for dy in (-T, 0.0, T):
                px, py = cx + dx, cy + dy
                if abs(px) > limit or abs(py) > limit:
                    continue
                r = rng.uniform(1.9, 3.2)
                blobs.append(((px, py, -P.MOSS_MAT_EMBED + rng.uniform(-0.6, 0.4)),
                              r, 1.0))
                for _ in range(3):
                    blobs.append((
                        (px + rng.uniform(-0.9, 0.9) * r,
                         py + rng.uniform(-0.9, 0.9) * r,
                         -P.MOSS_MAT_EMBED + rng.uniform(0.3, 1.6)),
                        rng.uniform(0.65, 1.4),
                        rng.uniform(0.30, 0.65)))
    field = metaball_field((n, n, nz), pitch, (x0, x0, z0), blobs)
    m = field_mesh(field, pitch, (x0, x0, z0), threshold=0.55, smooth=4)
    m = _displace(m, amp=0.16, freq=1.35, seed=seed + 9.0)
    return _largest_body(m)


def floor_moss(seed: int = 1) -> trimesh.Trimesh:
    """2x2 mossy-stone floor SURFACE on `base_floor`: flagstones + fused carpet.

    The connector is in the base (docs/OPENFORGE-SPEC.md). The stone is the
    styled flagstone plate (`geo.floor_tile`, same joints/wear/grid as the
    dressed floors); the moss mat is a fused, lobed carpet that grows out of the
    joints and mounds over the stones. It keeps its own declared height.
    """
    T = P.TILE
    rim = T - 2 * P.LOCATE_CLEAR
    rng = np.random.default_rng(seed)

    step = P.MOSS_TILE_SPACING
    coords = np.arange(-T / 2 + 3.0, T / 2 - 2.5, step)
    cells = max(len(coords) ** 2, 1)
    prob = min(0.80, 1.5 * P.MOSS_TILE_CLUMPS / cells)
    centers = [(x + rng.uniform(-1.8, 1.8), y + rng.uniform(-1.8, 1.8))
               for x in coords for y in coords if rng.random() < prob]

    # extra patches along the two horizontal flagstone joints
    edges = np.linspace(-T / 2, T / 2, 4)
    for yj in edges[1:3]:
        for x in np.arange(-T / 2 + 3, T / 2 - 2, 3.5):
            centers.append((x + rng.uniform(-0.8, 0.8), yj + rng.uniform(-0.6, 0.6)))

    centers = [(x, y) for x, y in centers if not _near_corner(x, y, T)]
    carpet = intersection(
        [_moss_carpet(centers, seed),
         geo.box(-rim / 2, rim / 2, -rim / 2, rim / 2, -200.0, 200.0)],
        engine="manifold")                         # the mount clips here anyway
    plate_h = P.NATURE_MOSS_H - float(carpet.bounds[1][2])
    if plate_h < P.NATURE_PLATE_MIN:
        raise ValueError(f"floor_moss: {plate_h:.2f} mm of plate under the carpet")
    plate = geo.floor_tile(h=plate_h)          # flagstones + wear + grid joint

    body = _mount_surface(carpet, P.NATURE_MOSS_H, plate=plate)
    # R7.15: the stone joint that divides the tile is the MAJOR joint, so it has
    # to cut the moss too - moss grows IN the joint, it does not bridge it. The
    # shared joint profile is re-cut from above the moss down to the joint floor.
    joint = geo.grid_channel_cuts(T, T, P.BASE_H + P.NATURE_MOSS_H + 1.0,
                                  floor=P.BASE_H + plate_h - P.GRID_CHANNEL_D)
    body = difference([body, union(joint, engine="manifold")], engine="manifold")
    body = intersection([body, geo.box(-rim / 2, rim / 2, -rim / 2, rim / 2,
                                       -20, 60)], engine="manifold")
    return _tile_border(body, P.BASE_H + plate_h + 0.05, 1.5, size=rim)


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
    """2x2 maple-litter floor SURFACE on `base_floor`: a full carpet of leaves.

    The connector is in the base (docs/OPENFORGE-SPEC.md). A leaf-coloured mat
    covers the plate and overlapping leaves cover every part of it, so no stone
    or soil shows through. Leaf veins are raised 0.6 mm geometry; the material
    only tints the relief. Authored in the surface frame (z = 0 = plate top).
    """
    T = P.TILE
    rim = T - 2 * P.LOCATE_CLEAR
    # the mat is the carpet's floor: embedded 0.5 into the plate (R7.13)
    body = geo.box(-rim / 2, rim / 2, -rim / 2, rim / 2,
                   -0.5, P.MAPLE_MAT_H)

    rng = np.random.default_rng(seed)
    parts = [body]

    def _leafed(poly, wx, wy, r, ang, z0):
        leaf = trimesh.creation.extrude_polygon(poly, height=P.MAPLE_T)
        leaf.apply_translation([0, 0, z0])
        veins = _maple_veins(wx, wy, r, ang, z0 + P.MAPLE_T)
        if veins:
            # clip each leaf's veins to that leaf's own footprint: supported,
            # and no ridge can bridge the gap to a lower leaf.
            prism = trimesh.creation.extrude_polygon(
                poly, height=P.MAPLE_T + 2.0)
            prism.apply_translation([0, 0, z0 - 0.5])
            veins = intersection(
                [union(veins, engine="manifold"), prism], engine="manifold")
            leaf = union([leaf, veins], engine="manifold")
        parts.append(leaf)

    layers = ((P.MAPLE_UNDER, P.MAPLE_UNDER_R, 0.0),
              (P.MAPLE_TOP, P.MAPLE_TOP_R, P.MAPLE_T),
              (P.MAPLE_SMALL, P.MAPLE_SMALL_R, P.MAPLE_T))
    for count, rrange, z0 in layers:
        if count <= 1:
            continue
        n = max(2, int(math.ceil(count ** 0.5)))
        for cx, cy in _jitter_grid(T, n, rng):
            r = rng.uniform(*rrange)
            ang = rng.uniform(0, 2 * np.pi)
            variant = rng.uniform(0, 2 * np.pi)
            for wx, wy in _wrap_copies(cx, cy, r, T):
                _leafed(_maple_poly(wx, wy, r, ang, variant),
                        wx, wy, r, ang, z0)

    # large focal leaves at the same height: broad silhouettes + visible stems
    for cx, cy in _jitter_grid(T, 2, rng, jitter=0.45):
        r = rng.uniform(*P.MAPLE_FOCAL_R)
        ang = rng.uniform(0, 2 * np.pi)
        variant = rng.uniform(0, 2 * np.pi)
        for wx, wy in _wrap_copies(cx, cy, r, T):
            _leafed(_maple_poly(wx, wy, r, ang, variant),
                    wx, wy, r, ang, P.MAPLE_T)

    body = union(parts, engine="manifold")
    # R7.15: the 5-ft division is a parting in the litter - the leaf pile is cut
    # back to just above the mat along each interior line, so the cell edge reads
    # without planing the leaves flat or losing the carpet.
    joint = geo.grid_channel_cuts(T, T, 4.0,
                                  floor=P.MAPLE_MAT_H - 0.1, w=2.0)
    body = difference([body, union(joint, engine="manifold")], engine="manifold")
    body = intersection([body, geo.box(-rim / 2, rim / 2, -rim / 2, rim / 2,
                                       -20, 20)], engine="manifold")
    body = _largest_body(body)
    body = _tile_border(body, P.MAPLE_MAT_H, 2.0, size=rim)
    return _mount_surface(body, P.NATURE_MAPLE_H)


# ---------------------------------------------------------------- gravel tile
def floor_gravel(seed: int = 1) -> trimesh.Trimesh:
    """Standard soil tile with a periodic dirt surface and embedded pebbles."""
    T = P.TILE
    body = bases.floor_base()

    xs, ys, rel = _dirt_relief(seed + 5, relief_scale=0.30)
    top = P.BASE_H + rel                         # shallow soil between the stones
    body = union([body, _heightfield_solid(xs, ys, top, P.BASE_H - 0.6)],
                 engine="manifold")

    rng = np.random.default_rng(seed + 17)
    parts = [body]
    for _ in range(P.GRAVEL_TILE_COUNT):
        r = rng.uniform(*P.GRAVEL_TILE_R)
        cx = rng.uniform(-T / 2, T / 2)
        cy = rng.uniform(-T / 2, T / 2)
        if (_near_corner(cx, cy, T)
                or _near_edge(cx, cy, T, P.DIRT_EDGE_KEEPOUT + 0.8)
                or _on_grid(cx, cy, r + P.GRID_CHANNEL_W)):
            continue
        sy = rng.uniform(0.75, 1.15)
        for wx, wy in _wrap_copies(cx, cy, r, T):
            s = trimesh.creation.icosphere(subdivisions=0, radius=r)
            s.apply_scale([1.0, sy, 0.55])
            s.apply_transform(trimesh.transformations.rotation_matrix(
                rng.uniform(0, 2 * np.pi), rng.normal(size=3)))
            s.apply_translation([wx, wy, P.BASE_H + 0.10])
            parts.append(s)

    body = union(parts, engine="manifold")
    body = intersection([body, geo.box(-T / 2, T / 2, -T / 2, T / 2, 0, 20)],
                        engine="manifold")
    return _clear_sockets(_tile_border(body, P.BASE_H + 0.06, 1.5))
