"""Import the OpenForge base set as-is and verify that our own connectors mate
with it socket-for-socket.

    python src/build_openforge.py

Writes  web/openforge.glb   the 21 imported reference pieces, unmodified
        web/openforge_sockets.json   measured socket layout per piece
Exits nonzero if one of OUR connectors does not line up with its OpenForge
counterpart (same footprint -> same socket centres).

The set itself is written by `src/sets.py` from the same `IMPORTS` manifest; this
script is the import + socket-compatibility gate. `contract_match()` is the one
definition of "the same connector by contract", shared with the derived
"contract-identical to" column in `sets/generic/README.md` (R8.1).
"""
import json
import os
import sys

import trimesh
from shapely.geometry import Polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bases          # noqa: E402
import geo            # noqa: E402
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


# Contract-identity tolerances: the measured OpenForge pieces are the reference,
# so a connector is "the same part by contract" when every socket centre and the
# overall envelope agree to within print/measurement noise (R8.1 - one shared
# comparison, no per-part map).
SOCKET_MATCH_MM = 0.25
EXTENT_MATCH_MM = 0.15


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


def contract_match(mesh, other):
    """True when two meshes are the same connector BY CONTRACT.

    Contract = the mating geometry: same socket count, every socket centre within
    `SOCKET_MATCH_MM`, and the overall envelope within `EXTENT_MATCH_MM`. This is
    the comparison the compatibility gate below uses, and the derived
    "contract-identical to" column reuses it - one definition, no map (R8.1).
    """
    if not all(abs(float(x) - float(y)) <= EXTENT_MATCH_MM
               for x, y in zip(mesh.extents, other.extents)):
        return False
    a, b = socket_centres(mesh), socket_centres(other)
    if len(a) != len(b):
        return False
    return all(abs(p[0] - q[0]) <= SOCKET_MATCH_MM
               and abs(p[1] - q[1]) <= SOCKET_MATCH_MM
               for p, q in zip(a, b))


def reference_for(mesh, imported):
    """Label of the imported part `mesh` is contract-identical to, or None.

    Several imported parts can pass `contract_match` (an electronics base shares
    the plain frame's sockets); resolve the tie by the closest volume so the
    answer is deterministic without naming a preferred file.
    """
    matches = [label for label, other in imported.items()
               if contract_match(mesh, other)]
    if not matches:
        return None
    return min(matches, key=lambda label: abs(
        float(imported[label].volume) - float(mesh.volume)))


def main():
    if not os.path.isdir(SRC):
        sys.exit(f"missing {SRC} - copy the reference STLs into assets/openforge/")

    items = []
    meshes = {}
    report = {}
    for fn, label in IMPORTS:
        path = os.path.join(SRC, fn)
        if not os.path.exists(path):
            print(f"  skip (missing) {fn}")
            continue
        m = trimesh.load(path, force="mesh")
        meshes[label] = m
        report[label] = {"file": fn, "size": [round(float(v), 2) for v in m.extents],
                         "sockets": socket_centres(m)}
        items.append((label, m))

    # the set GLB is written by src/sets.py (one writer per set); this script is
    # the import + socket-compatibility gate. The openforge set is imported
    # reference only: our wall-side connectors are catalogued in `generic`.
    import sets
    out = sets.export_glb(sets.catalogue(items), "openforge.glb")
    print(f"wrote {out}  ({len(items)} pieces)")

    with open(webpath("openforge_sockets.json"), "w") as fh:
        json.dump(report, fh, indent=1)

    # ---- connectivity: our connector vs the OpenForge piece of the same size --
    print("\ncompatibility (our connector vs the imported OpenForge base):")
    pairs = [("base_floor", "of_2x2"), ("base_floor_half", "of_2x1"),
             ("base_floor_small", "of_1x1"), ("base_floor_4x1", "of_4x1")]
    ok = True
    our = {"base_floor": bases.floor_base(),
           "base_floor_half": bases.floor_half_base(),
           "base_floor_small": bases.floor_small_base(),
           "base_floor_4x1": geo.base_frame((4 * P.GRID, P.GRID))}
    for mine, theirs in pairs:
        a = socket_centres(our[mine])
        b = report[theirs]["sockets"]
        same = contract_match(our[mine], meshes[theirs])
        ok &= same
        print(f"  {'ok ' if same else 'X  '}{mine:18s} {len(a)} sockets vs "
              f"{theirs} {len(b)}  {'aligned' if same else 'MISALIGNED'}")
    # wall base occupies the same socket line as the floor edge it butts against
    wb = socket_centres(bases.separate_wall_base(P.TILE))
    fl = [c for c in socket_centres(bases.floor_base()) if c[1] > P.TILE / 4]
    same = (len(wb) == len(fl)
            and all(abs(p[0] - q[0]) <= SOCKET_MATCH_MM
                    for p, q in zip(sorted(wb), sorted(fl))))
    ok &= same
    print(f"  {'ok ' if same else 'X  '}base_swall_2x1     {len(wb)} sockets on the "
          f"floor-edge line, {'aligned' if same else 'MISALIGNED'} with the 2x2 floor edge")
    print("\nall templates connect" if ok else "\nTEMPLATES DO NOT CONNECT")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
