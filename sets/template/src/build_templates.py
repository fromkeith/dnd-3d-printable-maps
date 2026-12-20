"""Plain template TOPS - the surfaces that sit on a base.

    python src/build_templates.py      ->  web/template.glb (the template set)

The real module lives with its set (`sets/template/src/build_templates.py`);
`src/build_templates.py` is a shim that loads it under this module name, so the
command above still works from the repo root. Print STLs go to the set folder
(`sets/template/stl/`) through `stlpaths.stlp` like every other part.

Naming convention (also in docs/OPENFORGE-SPEC.md):
    base_<what>      the 6 mm connector frame (sockets, glue-alignment bosses)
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

from trimesh.boolean import difference, intersection, union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bases                  # noqa: E402
import geo                    # noqa: E402
import params as P            # noqa: E402


def well(sx, sy):
    """Clear opening of a hollow base (the 13.7 band round it is solid)."""
    return sx - 2 * P.BASE_BAND, sy - 2 * P.BASE_BAND


def _rim(sx, sy):
    """Surface plate, inset by one LOCATE_CLEAR so print variance can never make
    a top proud of its base (two tiles would otherwise fight at the seam)."""
    ix, iy = sx - 2 * P.LOCATE_CLEAR, sy - 2 * P.LOCATE_CLEAR
    return geo.box(-ix / 2, ix / 2, -iy / 2, iy / 2,
                   P.BASE_H, P.BASE_H + P.SURFACE_H)


def _gridded(body, sx, sy):
    """Divide a plain top on the 5-ft grid, with a jointed border (R7.15).

    The template family is the plain starting point for a new surface, so it
    demonstrates the rule: a major joint at every interior 25.4 mm line, and a
    matching joint just inside the rim so the perimeter reads as a boundary too.
    The rim keeps a flat GRID_BORDER_INSET lip so two tiles still butt flush.
    """
    cuts = geo.grid_channel_cuts(sx, sy, P.BASE_H + P.SURFACE_H,
                                 border=P.GRID_BORDER_INSET)
    return difference([body, union(cuts, engine="manifold")], engine="manifold")


def flat_top(sx, sy):
    """Top for a SOLID base (1-wide pieces): flat plate, glued."""
    return _gridded(_rim(sx, sy), sx, sy)


def insert_top(sx, sy):
    """Top for a HOLLOW base: rim rests on the frame, skirt drops into the well."""
    wx, wy = well(sx, sy)
    skirt = geo.box(-(wx / 2 - P.LOCATE_CLEAR), wx / 2 - P.LOCATE_CLEAR,
                    -(wy / 2 - P.LOCATE_CLEAR), wy / 2 - P.LOCATE_CLEAR,
                    P.BASE_H - P.FLOOR_SKIRT_H, P.BASE_H)
    return _gridded(union([_rim(sx, sy), skirt], engine="manifold"), sx, sy)


def templates():
    return {
        # hollow bases -> drop-in
        "template_floor_2x2": insert_top(P.TILE, P.TILE),
        # solid bases -> flat + glue
        "template_floor_2x1": flat_top(P.TILE, P.GRID),
        "template_floor_1x1": flat_top(P.GRID, P.GRID),
        # walls drop onto base_swall_* and glue over the locating bosses
        "template_wall_1x1": bases.separate_wall(P.GRID),
        "template_wall_2x1": bases.separate_wall(P.TILE),
        "template_wall_3x1": bases.separate_wall(3 * P.GRID),
        "template_wall_4x1": bases.separate_wall(4 * P.GRID),
    }


def main():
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

    # ---- fit gate: template wall drops onto its base over the locating bosses
    wall = templates()["template_wall_2x1"]
    base = bases.separate_wall_base(P.TILE)
    clash = intersection([base, wall], engine="manifold")
    clash_vol = 0.0 if clash is None else float(clash.volume)
    shifted = wall.copy()
    shifted.apply_translation([P.WALL_LOCATE_CLEAR + 0.15, 0, 0])
    off = intersection([base, shifted], engine="manifold")
    off_vol = 0.0 if off is None else float(off.volume)
    boss_ok = all(base.contains([[x, P.WALL_LOCATE_CY,
                                 P.BASE_H + P.WALL_LOCATE_H * 0.5]])[0]
                  for x in geo.wall_locate_xs(P.TILE))
    pocket_ok = all(not wall.contains([[x, P.WALL_LOCATE_CY,
                                       P.BASE_H + P.WALL_LOCATE_POCKET_DEPTH * 0.5]])[0]
                    for x in geo.wall_locate_xs(P.TILE))
    wfits = clash_vol <= 1e-6 and off_vol > 1e-3 and boss_ok and pocket_ok
    ok &= wfits
    print(f"  {'ok ' if wfits else 'X  '}template_wall_2x1 drops over 2 locating bosses: "
          f"seat dig {clash_vol:.3f} mm3, {P.WALL_LOCATE_CLEAR} mm/side clear, "
          f"mis-shift {P.WALL_LOCATE_CLEAR + 0.15:.2f} mm digs {off_vol:.2f} mm3")

    # the set GLB is written by src/sets.py (one writer per set); this script is
    # the template fit gate + STL export.
    import sets
    out = sets.export_glb(sets.catalogue(items), "template.glb")
    print(f"wrote {out} ({len(items)} templates)")

    # print files: every template (floor and wall) is exported here now that the
    # `swall_*` duplicate is retired; one family, one STL per surviving name.
    # `stlpaths.stlp` routes each name to its set folder (sets/template/stl/),
    # the same rule build.py uses - never a hand-built path (R8.1).
    from stlpaths import stlp
    for tname, tmesh in templates().items():
        tmesh.export(stlp(tname + ".stl"))
    print(f"wrote {len(templates())} template STLs to sets/template/stl/")
    for name in sorted(templates()):
        print("  ", name)
    print("\ntemplates fit their bases" if ok else "\nTEMPLATES DO NOT FIT")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
