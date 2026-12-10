"""Import the OpenForge base set as-is, add our separate-wall bases, and verify
that our own templates mate with them socket-for-socket.

    python src/build_openforge.py

Writes  web/openforge.glb   the imported pieces + our wall bases
        web/openforge_sockets.json   measured socket layout per piece
Exits nonzero if one of OUR templates does not line up with its OpenForge
counterpart (same footprint -> same socket centres).
"""
import json
import os
import sys

import numpy as np
import trimesh
from shapely.geometry import Polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bases          # noqa: E402
import params as P    # noqa: E402
from stlpaths import webpath  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "assets", "openforge")

# OpenForge reference set, as shipped (name -> how it is labelled in the viewer)
IMPORTS = [
    ("1x1.stl", "of_1x1"), ("1x2.stl", "of_1x2"), ("1x3.stl", "of_1x3"),
    ("1x4.stl", "of_1x4"), ("2x1.stl", "of_2x1"), ("2x2.stl", "of_2x2"),
    ("2x3.stl", "of_2x3"), ("2x4.stl", "of_2x4"), ("3x1.stl", "of_3x1"),
    ("3x2.stl", "of_3x2"), ("3x3.stl", "of_3x3"), ("3x4.stl", "of_3x4"),
    ("4x1.stl", "of_4x1"), ("4x2.stl", "of_4x2"), ("4x3.stl", "of_4x3"),
    ("4x4.stl", "of_4x4"), ("6x6.stl", "of_6x6"),
    ("6x6_+grid.stl", "of_6x6_grid"),
    ("notch_3x3.stl", "of_notch_3x3"), ("notch_4x4.stl", "of_notch_4x4"),
    ("electronics_2x2.stl", "of_electronics_2x2"),
]


def socket_centres(mesh, z=None):
    """Socket centres in the tile's own frame (centre of footprint at origin)."""
    z = P.BASE_H / 2 if z is None else z
    b = mesh.bounds
    cx, cy = (b[0][0] + b[1][0]) / 2, (b[0][1] + b[1][1]) / 2
    sec = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    out = []
    if sec is None:
        return out
    for path in sec.discrete:
        try:
            poly = Polygon(path)
            a = abs(poly.area)
        except Exception:
            continue
        if 20.0 < a < 45.0:
            c = poly.centroid
            out.append((round(float(c.x - cx), 2), round(float(c.y - cy), 2)))
    return sorted(out)


def grid_layout(items, pitch, cols=6):
    """Place parts on a shelf grid; returns {name: (mesh, translation)}."""
    placed = {}
    x = y = 0.0
    row_h = 0.0
    col = 0
    for name, mesh in items:
        w, d = mesh.extents[0], mesh.extents[1]
        if col >= cols:
            x, col, y, row_h = 0.0, 0, y + row_h + pitch, 0.0
        b = mesh.bounds
        off = np.array([x - b[0][0], y - b[0][1], -b[0][2]])
        placed[name] = (mesh, off)
        x += w + pitch
        row_h = max(row_h, d)
        col += 1
    return placed


def main():
    if not os.path.isdir(SRC):
        sys.exit(f"missing {SRC} - copy the reference STLs into assets/openforge/")

    scene = trimesh.Scene()
    items = []
    report = {}
    for fn, label in IMPORTS:
        path = os.path.join(SRC, fn)
        if not os.path.exists(path):
            print(f"  skip (missing) {fn}")
            continue
        m = trimesh.load(path, force="mesh")
        report[label] = {"file": fn, "size": [round(float(v), 2) for v in m.extents],
                         "sockets": socket_centres(m)}
        items.append((label, m))

    # our separate-wall bases belong in the same catalogue: they are the wall
    # side of the OpenForge connection
    for length, label in ((P.GRID, "base_swall_1x1"), (P.TILE, "base_swall_2x1"),
                          (3 * P.GRID, "base_swall_3x1"), (4 * P.GRID, "base_swall_4x1")):
        m = bases.separate_wall_base(length)
        report[label] = {"file": "ours", "size": [round(float(v), 2) for v in m.extents],
                         "sockets": socket_centres(m), "ours": True}
        items.append((label, m))

    for name, (mesh, off) in grid_layout(items, pitch=14.0).items():
        mesh = mesh.copy()
        mesh.apply_translation(off)
        scene.add_geometry(mesh, geom_name=name, node_name=name)

    out = webpath("openforge.glb")
    scene.export(out)
    print(f"wrote {out}  ({len(scene.geometry)} pieces)")

    with open(webpath("openforge_sockets.json"), "w") as fh:
        json.dump(report, fh, indent=1)

    # ---- connectivity: our template vs the OpenForge piece of the same size --
    print("\ncompatibility (our template vs the imported OpenForge base):")
    pairs = [("base_floor", "of_2x2"), ("base_floor_half", "of_2x1"),
             ("base_floor_small", "of_1x1")]
    ok = True
    our = {"base_floor": bases.floor_base(), "base_floor_half": bases.floor_half_base(),
           "base_floor_small": bases.floor_small_base()}
    for mine, theirs in pairs:
        a = socket_centres(our[mine])
        b = report[theirs]["sockets"]
        same = (len(a) == len(b)
                and all(abs(p[0] - q[0]) <= 0.25 and abs(p[1] - q[1]) <= 0.25
                        for p, q in zip(a, b)))
        ok &= same
        print(f"  {'ok ' if same else 'X  '}{mine:18s} {len(a)} sockets vs "
              f"{theirs} {len(b)}  {'aligned' if same else 'MISALIGNED'}")
    # wall base occupies the same socket line as the floor edge it butts against
    wb = socket_centres(bases.separate_wall_base(P.TILE))
    fl = [c for c in socket_centres(bases.floor_base()) if c[1] > P.TILE / 4]
    same = (len(wb) == len(fl)
            and all(abs(p[0] - q[0]) <= 0.25 for p, q in zip(sorted(wb), sorted(fl))))
    ok &= same
    print(f"  {'ok ' if same else 'X  '}base_swall_2x1     {len(wb)} sockets on the "
          f"floor-edge line, {'aligned' if same else 'MISALIGNED'} with the 2x2 floor edge")
    print("\nall templates connect" if ok else "\nTEMPLATES DO NOT CONNECT")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
