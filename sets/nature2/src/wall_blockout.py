"""nature2 wall blockouts: three low natural barriers as watertight meshes.

Concept gate, not a print part: the forms ride a plain 50.8 x 12.7 x 6 mm slab
standing in for base_swall_2x1 (the locating bosses and sockets are not modelled here).
Each blockout is one connected body, exported as a GLB for a 3/4 blind read.

Run from the project root:
    .venv\\Scripts\\python.exe sets\\nature2\\src\\wall_blockout.py
"""

from __future__ import annotations

import os
import sys

import numpy as np
import trimesh
from trimesh.transformations import rotation_matrix, translation_matrix

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
OUT = os.path.join(ROOT, "tmp", "nature2", "blockout")

LEN, DEPTH, BASE_H = 50.8, 12.7, 6.0


def _place(mesh, x=0.0, y=0.0, z=0.0, rot=None):
    if rot is not None:
        mesh.apply_transform(rot)
    mesh.apply_transform(translation_matrix([x, y, z]))
    return mesh


def base_slab(length=LEN, depth=DEPTH):
    return _place(trimesh.creation.box(extents=[length, depth, BASE_H]), z=BASE_H / 2)


def ellipsoid(rx, ry, rz, x=0.0, y=0.0, z=0.0):
    m = trimesh.creation.icosphere(subdivisions=2, radius=1.0)
    m.apply_scale([rx, ry, rz])
    return _place(m, x, y, z)


def rock(rx, ry, rz, x=0.0, y=0.0, z=0.0, seed=0, subdiv=1):
    """Faceted, chipped rock: low-subdivision icosphere with jittered vertices."""
    rng = np.random.default_rng(seed)
    m = trimesh.creation.icosphere(subdivisions=subdiv, radius=1.0)
    v = m.vertices.copy()
    # radial jitter + a couple of flat-chip planes
    jitter = 1.0 + (rng.random((len(v), 1)) - 0.5) * 0.30
    v = v * jitter
    v[:, 1] *= 0.72  # flatten the depth a little
    m.vertices = v
    m.apply_scale([rx, ry, rz])
    return _place(m, x, y, z)


def cyl_x(radius, length, x=0.0, y=0.0, z=0.0, tilt=0.0):
    m = trimesh.creation.cylinder(radius=radius, height=length, sections=24)
    rot = rotation_matrix(np.pi / 2, [0, 1, 0])
    if tilt:
        rot = rotation_matrix(tilt, [0, 0, 1]) @ rot
    return _place(m, x, y, z, rot)


def union(parts):
    return trimesh.boolean.union(parts, engine="manifold")


def build_boulder():
    parts = [base_slab(50.8, 25.4)]
    # wide, deep cluster of big rounded boulders, not a line on a thin strip
    parts.append(rock(11.5, 10.0, 11.0, 0.0, 0.0, BASE_H + 8.0, seed=2, subdiv=0))
    parts.append(rock(9.0, 8.0, 9.5, -14.5, 3.0, BASE_H + 7.0, seed=3, subdiv=0))
    parts.append(rock(9.0, 8.5, 9.5, 14.5, -2.0, BASE_H + 7.5, seed=4, subdiv=1))
    parts.append(rock(7.0, 6.5, 7.5, 8.0, 7.2, BASE_H + 4.5, seed=5, subdiv=1))
    parts.append(rock(7.5, 7.0, 8.0, -8.0, -6.2, BASE_H + 5.0, seed=6, subdiv=0))
    # foot chips around the perimeter
    for idx, (x, y, s) in enumerate([(-20.8, 0, 2.7), (20.8, 1, 2.7),
                                     (-12, 9.0, 2.5), (4, 9.4, 2.3),
                                     (14, 9.0, 2.2), (-2, -9.6, 2.5),
                                     (12, -9.4, 2.3), (-17, -8.6, 2.2)]):
        parts.append(rock(s, s * 0.9, s * 0.9, x, y, BASE_H + 1.6, seed=20 + idx))
    m = union(parts)
    # fracture grooves on the front faces
    cutters = []
    for x, z0, z1 in [(-13.0, 9.0, 19.0), (1.0, 10.0, 23.0), (13.0, 8.0, 17.0)]:
        c = trimesh.creation.box(extents=[1.0, 3.0, z1 - z0])
        c.apply_transform(translation_matrix([x, -11.2, (z0 + z1) / 2]))
        cutters.append(c)
    m = trimesh.boolean.difference([m] + cutters, engine="manifold")
    return m


def build_log():
    parts = [base_slab()]
    logs = [(-0.3, 48.0, 4.4, BASE_H + 4.2),
            (0.8, 46.0, 4.0, BASE_H + 11.0),
            (-0.6, 44.0, 3.6, BASE_H + 16.0)]
    for cx, length, r, z in logs:
        parts.append(cyl_x(r, length, cx, 0.0, z))
        # cut ends: raised concentric growth rings so the ends read as sawn timber
        for side in (-1, 1):
            x_end = cx + side * (length / 2 + 0.15)
            for frac, thick in [(0.74, 0.7), (0.48, 0.8), (0.24, 0.9)]:
                ring = trimesh.creation.cylinder(radius=r * frac, height=thick,
                                                 sections=20)
                rot = rotation_matrix(np.pi / 2, [0, 1, 0])
                parts.append(_place(ring, x_end, 0.0, z, rot))
    # angled sharpened stakes: round shaft + conical point
    for x, h, tilt, y in [(-14.0, 7.0, 0.42, -0.4), (0.0, 9.0, 0.36, -0.5),
                          (14.0, 6.5, 0.40, -0.4)]:
        tip_h = 2.6
        body_h = h - tip_h
        rot = rotation_matrix(tilt, [1, 0, 0])
        shaft = trimesh.creation.cylinder(radius=1.7, height=body_h, sections=16)
        shaft.apply_transform(translation_matrix([0, 0, body_h / 2]))
        tip = trimesh.creation.cone(radius=1.7, height=tip_h, sections=16)
        tip.apply_transform(translation_matrix([0, 0, body_h]))
        for part in (shaft, tip):
            part.apply_transform(rot)
            part.apply_transform(
                translation_matrix([x, y, BASE_H + 16.0 + 3.6 - 1.8]))
            parts.append(part)
    # two lashing bands around the log stack
    for x in (-9.0, 9.0):
        band = trimesh.creation.box(extents=[2.0, 10.0, 19.0])
        band.apply_transform(
            translation_matrix([x, 0.0, BASE_H + 9.8]))
        parts.append(band)
    return union(parts)


def build_brush():
    parts = [base_slab(50.8, 25.4)]
    # four staggered bushes filling a wide 50.8 x 25.4 footprint
    bushes = [(-15.5, -3.0, 14.0, 10.5), (-4.5, 3.2, 19.0, 11.5),
              (7.5, -2.4, 17.0, 11.5), (17.0, 3.0, 12.5, 8.5)]
    for cx, cy, top, spread in bushes:
        stem_h = top * 0.45 + 1.5
        for dx in (-1.8, 0.0, 1.8):
            stem = trimesh.creation.cylinder(radius=1.2, height=stem_h,
                                             sections=16)
            parts.append(_place(stem, cx + dx, cy, BASE_H + stem_h / 2))
        rng = np.random.default_rng(int(abs(cx) * 13 + 7))
        # rounded lobes in two staggered rows so each bush has real depth
        for _ in range(13):
            rx = spread * (0.30 + rng.random() * 0.22)
            ry = rx * (0.75 + rng.random() * 0.15)
            rz = spread * (0.24 + rng.random() * 0.20)
            ox = (rng.random() - 0.5) * spread * 0.75
            oy = (rng.random() - 0.5) * spread * 0.42
            oz = (rng.random() - 0.5) * spread * 0.45
            parts.append(ellipsoid(rx, ry, rz, cx + ox, cy + oy,
                                   BASE_H + top * 0.72 + oz))
        # low foliage skirt hides stems and softens the base edge
        for _ in range(8):
            rx = spread * (0.25 + rng.random() * 0.18)
            ox = (rng.random() - 0.5) * spread * 0.85
            oy = (rng.random() - 0.5) * spread * 0.45
            parts.append(ellipsoid(rx, rx * 0.8, rx * 0.55,
                                   cx + ox, cy + oy,
                                   BASE_H + 1.8 + rng.random() * 1.4))
        # small flat leaf blades around the canopy
        for _ in range(20):
            a = rng.random() * np.pi * 2
            el = rng.random() * 1.35 - 0.15
            dx = np.cos(a) * np.cos(el)
            dy = np.sin(a) * np.cos(el) * 0.8
            dz = np.sin(el)
            n = np.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
            dx, dy, dz = dx / n, dy / n, dz / n
            px = np.clip(cx + dx * spread * 0.34, -23.0, 23.0)
            py = np.clip(cy + dy * spread * 0.26, -10.0, 10.0)
            pz = BASE_H + top * 0.72 + dz * top * 0.30
            leaf = trimesh.creation.icosphere(subdivisions=1, radius=1.0)
            leaf.apply_scale([1.5 + rng.random() * 0.9, 0.8, 0.45])
            leaf.apply_transform(
                trimesh.geometry.align_vectors([1, 0, 0], [dx, dy, dz]))
            leaf.apply_transform(translation_matrix(
                [px + dx * 0.6, py + dy * 0.6, pz + dz * 0.6]))
            parts.append(leaf)
    return union(parts)


BUILDERS = {
    "n2_block_boulder": (build_boulder, [0.55, 0.54, 0.52, 1.0],
                         [0.43, 0.43, 0.41, 1.0]),
    "n2_block_log": (build_log, [0.45, 0.33, 0.23, 1.0],
                     [0.43, 0.43, 0.41, 1.0]),
    "n2_block_brush": (build_brush, [0.36, 0.55, 0.24, 1.0],
                       [0.33, 0.27, 0.20, 1.0]),
}


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    for name, (fn, color, base_col) in BUILDERS.items():
        m = fn()
        # drop boolean dust: keep the single main body
        comps = m.split(only_watertight=False)
        if len(comps) > 1:
            m = max(comps, key=lambda p: abs(p.volume))
        # drop to the bed and centre in X/Y
        m.apply_translation([-(m.bounds[0][0] + m.bounds[1][0]) / 2,
                             -(m.bounds[0][1] + m.bounds[1][1]) / 2,
                             -m.bounds[0][2]])
        bodies = len(m.split(only_watertight=False))
        cols = np.tile(np.array(color), (len(m.vertices), 1))
        cols[m.vertices[:, 2] <= BASE_H + 0.05] = np.array(base_col)
        m.visual.vertex_colors = cols
        path = os.path.join(OUT, name + ".glb")
        m.export(path)
        ext = m.extents
        print(f"{name}: {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm  "
              f"watertight={m.is_watertight} bodies={bodies}  -> {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
