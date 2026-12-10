"""Plain template TOPS — the surfaces that sit on a base.

    python src/build_templates.py      ->  web/templates.glb

Naming convention (also in docs/OPENFORGE-SPEC.md):
    base_<what>      the 6 mm connector frame (sockets, dovetail)
    template_<what>  the plain surface that drops onto a base; styled variants
                     are made by decorating a template, never by adding a
                     connector to a top.

Retention (docs/OPENFORGE-SPEC.md):
    2x2 and larger bases are hollow with a through-well -> the top carries a
    SKIRT that drops into the well and a RIM that rests on the 13.7 mm frame,
    so it is located on four sides. 1-wide bases are solid -> flat top, glued.
"""
import os
import sys

import trimesh
from trimesh.boolean import union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bases                  # noqa: E402
import geo                    # noqa: E402
import params as P            # noqa: E402
from stlpaths import webpath  # noqa: E402
from build_openforge import grid_layout  # noqa: E402


def well(sx, sy):
    """Clear opening of a hollow base (the 13.7 band round it is solid)."""
    return sx - 2 * P.BASE_BAND, sy - 2 * P.BASE_BAND


def _rim(sx, sy):
    """Surface plate, inset by one LOCATE_CLEAR so print variance can never make
    a top proud of its base (two tiles would otherwise fight at the seam)."""
    ix, iy = sx - 2 * P.LOCATE_CLEAR, sy - 2 * P.LOCATE_CLEAR
    return geo.box(-ix / 2, ix / 2, -iy / 2, iy / 2,
                   P.BASE_H, P.BASE_H + P.SURFACE_H)


def flat_top(sx, sy):
    """Top for a SOLID base (1-wide pieces): flat plate, glued."""
    return _rim(sx, sy)


def insert_top(sx, sy):
    """Top for a HOLLOW base: rim rests on the frame, skirt drops into the well."""
    wx, wy = well(sx, sy)
    skirt = geo.box(-(wx / 2 - P.LOCATE_CLEAR), wx / 2 - P.LOCATE_CLEAR,
                    -(wy / 2 - P.LOCATE_CLEAR), wy / 2 - P.LOCATE_CLEAR,
                    P.BASE_H - P.FLOOR_SKIRT_H, P.BASE_H)
    return union([_rim(sx, sy), skirt], engine="manifold")


def templates():
    return {
        # hollow bases -> drop-in
        "template_floor_2x2": insert_top(P.TILE, P.TILE),
        # solid bases -> flat + glue
        "template_floor_2x1": flat_top(P.TILE, P.GRID),
        "template_floor_1x1": flat_top(P.GRID, P.GRID),
        # walls slide onto base_swall_* by the dovetail tenon
        "template_wall_1x1": bases.separate_wall(P.GRID),
        "template_wall_2x1": bases.separate_wall(P.TILE),
        "template_wall_3x1": bases.separate_wall(3 * P.GRID),
        "template_wall_4x1": bases.separate_wall(4 * P.GRID),
    }


def main():
    scene = trimesh.Scene()
    items = list(templates().items())

    # ---- fit gate: a drop-in top must sit inside the well with clearance ----
    ok = True
    top = templates()["template_floor_2x2"]
    v = top.vertices[top.vertices[:, 2] < P.BASE_H - 0.01]
    skirt = float(v[:, 0].max() - v[:, 0].min())
    wx, wy = well(P.TILE, P.TILE)
    fits = (abs(skirt - (wx - 2 * P.LOCATE_CLEAR)) <= 0.02
            and top.bounds[1][2] <= P.TILE_TOTAL + 1e-6
            and (P.TILE - top.extents[0]) / 2 >= P.CLEAR_MIN - 1e-6)
    ok &= fits
    print(f"  {'ok ' if fits else 'X  '}template_floor_2x2 skirt {skirt:.2f} in well "
          f"{wx:.2f} ({P.LOCATE_CLEAR} mm/side), rim gap to base "
          f"{(P.TILE - top.extents[0]) / 2:.2f} mm/side, top at {top.bounds[1][2]:.2f}")

    for name, (mesh, off) in grid_layout(items, pitch=14.0, cols=4).items():
        m = mesh.copy()
        m.apply_translation(off)
        scene.add_geometry(m, geom_name=name, node_name=name)
    out = webpath("templates.glb")
    scene.export(out)
    print(f"wrote {out} ({len(scene.geometry)} templates)")

    # print files: floors here; the wall templates are exported by build.py
    # (stlpaths routes both under stl/templates/) so they are written once.
    tdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "stl", "templates")
    os.makedirs(tdir, exist_ok=True)
    floors = {k: v for k, v in templates().items() if k.startswith("template_floor")}
    for tname, tmesh in floors.items():
        tmesh.export(os.path.join(tdir, tname + ".stl"))
    print(f"wrote {len(floors)} floor STLs to stl/templates/")
    for name in scene.geometry:
        print("  ", name)
    print("\ntemplates fit their bases" if ok else "\nTEMPLATES DO NOT FIT")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
