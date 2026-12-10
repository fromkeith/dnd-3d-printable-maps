"""Plain template TOPS — the surfaces that sit on a base.

    python src/build_templates.py      ->  web/templates.glb

Naming convention (also in docs/OPENFORGE-SPEC.md):
    base_<what>      the 6 mm connector frame (sockets, dovetail)
    template_<what>  the plain surface that drops onto a base; styled variants
                     are made by decorating a template, never by adding a
                     connector to a top.
"""
import os
import sys

import trimesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bases                 # noqa: E402
import geo                   # noqa: E402
import params as P           # noqa: E402
from stlpaths import webpath  # noqa: E402
from build_openforge import grid_layout  # noqa: E402


def _top(sx, sy):
    """A plain floor top: the surface slab that glues onto a floor base."""
    return geo.box(-sx / 2, sx / 2, -sy / 2, sy / 2, P.BASE_H, P.BASE_H + P.SURFACE_H)


def templates():
    return {
        "template_floor_2x2": _top(P.TILE, P.TILE),
        "template_floor_2x1": _top(P.TILE, P.GRID),
        "template_floor_1x1": _top(P.GRID, P.GRID),
        "template_wall_1x1": bases.separate_wall(P.GRID),
        "template_wall_2x1": bases.separate_wall(P.TILE),
        "template_wall_3x1": bases.separate_wall(3 * P.GRID),
        "template_wall_4x1": bases.separate_wall(4 * P.GRID),
    }


def main():
    scene = trimesh.Scene()
    items = list(templates().items())
    for name, (mesh, off) in grid_layout(items, pitch=14.0, cols=4).items():
        m = mesh.copy()
        m.apply_translation(off)
        scene.add_geometry(m, geom_name=name, node_name=name)
    out = webpath("templates.glb")
    scene.export(out)
    print(f"wrote {out} ({len(scene.geometry)} templates)")
    for name in scene.geometry:
        print("  ", name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
