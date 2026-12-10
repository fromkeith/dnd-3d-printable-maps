# Base primitives — start here for any new piece

A **base** is the unstyled functional primitive for one OpenForge-compatible part:
the envelope, the connectors (magnet pockets / door slots / window or firebox
openings) and **nothing else**. No ashlar, planks, rivets, moss, runes or paint-level
relief. A theme is `base + style pass`; a new piece type is usually a base plus a
functional opening.

Source of truth:

- `src/bases.py` — the 14 base builders.
- `src/params.py` — every dimension/clearance (one surface, R8.2).
- `src/geo.py` — shared primitives the bases use (`wall_body`, `magnet_cutters`,
  `box`, `cyl`, `frustum`, `prism_xz`, `cyl_axis`, boolean wrappers).
- `src/checks.py` — `_check_bases()` gates every base the same way as styled parts.
- `src/build.py` — `BASES` registry, `bases_catalog()`, exports.
- `web/bases.glb` — live base catalog. `stl/bases/*.stl` — one STL per base.
- `src/materials.py` — the `base_primitive` family gives bases a neutral grey.

## The 14 bases

| base | bed footprint | height | connectors / openings |
|---|---|---|---|
| `base_floor` | 50.8 × 50.8 | 6.0 | 4 edge magnets (one per edge, z=3) |
| `base_wall` | 50.8 × 12.7 | 31.4 | end magnets + side magnets at x=0 (±Y) |
| `base_wall_long` | 76.2 × 12.7 | 31.4 | same as wall (3" run) |
| `base_wall_half` | 50.8 × 12.7 | 18.7 | same as wall (6 base + 12.7 parapet) |
| `base_wall_end` | 25.4 × 12.7 | 31.4 | one end magnet (−X) + side magnets; finished +X edge |
| `base_corner` | 63.5 × 63.5 | 31.4 | arm-end magnets + 2 inner-face magnets; 50.8 clear opening wraps a 2×2 tile |
| `base_door_double` | 50.8 × 12.7 | 31.4 | 30 mm pointed opening + 5.0 mm drop-in channel + 4.6 × 1.5 mm threshold groove; end/side magnets |
| `base_door_single` | 50.8 × 12.7 | 31.4 | 1" door bay (14 mm) + 1" solid pier, centre side magnet in the pier; channel + 4.6 × 1.5 mm threshold groove |
| `base_window_square` | 50.8 × 12.7 | 31.4 | 16 × 16 rectangular window (z 11–27) through the wall; end/side magnets |
| `base_fireplace` | 50.8 × 16.0 | 31.4 | gabled firebox + mantel; end magnets only |
| `base_dais` | 50.8 × 50.8 | 12.7 | no magnets (rests on a floor tile) |
| `base_stair` | 50.8 × 50.8 | 31.4 | no magnets (rests on a floor tile) |
| `base_platform` | 50.8 × 50.8 | 12.7 | square platform tile: 4 edge magnets; used for interior, edge and square-corner positions |
| `base_platform_corner_round` | 50.8 × 50.8 | 12.7 | round-corner tile: 4 edge magnets; filleted outer corner, R=25.4 |

### Raised platform set

The platform set is **two pieces**, not four: `base_platform` is the square tile
used everywhere (interior, straight edge and square corner), and
`base_platform_corner_round` is the round-corner tile. Both are a **raised floor
replacement**: same 50.8 mm footprint and magnet z=3 as `base_floor`, but a
**12.7 mm top** (the same one-half-inch rise as `base_dais`).

- **square platform:** all N×M positions use `base_platform`;
- **round platform:** four `base_platform_corner_round` corners + `base_platform`
  for every other position;
- **every tile carries four edge magnets**, including the outer edges, so the
  platform can butt and magnet to base floors/walls and to other platform tiles.

**Round corners use a fixed 25.4 mm outer-corner fillet.** The fillet leaves the
two outer sides straight, so the round-corner tile keeps the same four magnetic
edges as every other platform tile. A **2×2 round** platform is a rounded square
(squircle), not a mathematically perfect circle; a **3×3 round** platform keeps
the same corner radius. That is deliberate: the round option should read as a
circle, not be a perfect circle at every size. The **square** option works at any
size. The practical minimum for a round platform is 2×2 (four corners); a 1×2/1×N
strip cannot have four distinct corners.

Spec constants: 25.4 mm grid, 50.8 mm 2×2 tile, 6 mm base, 12.7 mm wall,
31.4 mm wall height. Magnets: **OpenForge bore Ø5.0 × 3.0 mm** (accepts 5×3,
5×2, 4×3, 4×2 mm and a 5 mm sphere; reference magnet 4.0 × 2.0 mm), 0.5 mm
base skin. Sliding fit: ≥0.1 mm/side on the full decorated envelope (the wide
door channel is 5.0 mm).

## How to clone a base into a new piece

1. **Pick the base** that already has the envelope + connections you need.
2. **Copy the mesh, then add a style pass** with `geo` cutters (subtract grooves)
   or `geo.union` for raised detail. Do **not** re-create the envelope or the
   magnet pockets by hand.
3. **Protect the connectors.** Style cuts must not intersect magnet pockets
   (z≈3, in the 6 mm base), door slots/channels, window/firebox openings. Keep
   ≥0.6 mm of material around pockets (R1.1).
4. **Add a gate.** Every new sliding/insert/spec/opening interface gets a check in
   `src/checks.py` the same turn (R7.3/R2.10), then build + gates.
5. **Name + material.** Pick a name that matches a `src/materials.py` family (or
   add a family). Export is routed by `src/stlpaths.py`.

### Minimal theme example

```python
import params as P
import geo
import bases


def wall_marble():
    """A new wall theme: plain base + shallow veining grooves."""
    m = bases.wall_base(P.TILE)                 # envelope + magnets preserved
    cuts = []
    # grooves only on the free face, away from the magnet band (z=3) and cap
    for y in (-3.0, 1.5, 5.0):
        cuts.append(geo.box(-24, 24, P.WALL_T / 2 - 0.5, P.WALL_T / 2 + 1,
                            y + 10, y + 10.6))
    return geo.difference([m, geo.union(cuts, engine="manifold")], engine="manifold")
```

For a **new piece type** with a functional opening, start from the closest base and
only add the opening (and any matching leaf/insert as its own part):

```python
def wall_arrow_slit():
    m = bases.wall_base(P.TILE)
    slit = geo.box(-2, 2, -P.WALL_T / 2 - 1, P.WALL_T / 2 + 1, 12, 26)
    return geo.difference([m, slit], engine="manifold")
```

## Wiring a new base into the project

1. Add the builder to `src/bases.py`.
2. Register it in `BASES` in `src/build.py` (it then exports to `stl/bases/` and
   appears in `web/bases.glb` automatically).
3. Add its bed footprint + height and any connector/opening probe to
   `_check_bases()` in `src/checks.py`.
4. If it is a new styled part (not just a base), add it to `PARTS` and add its
   specific invariants to `run_checks()`.
5. Run the loop: `src/build.py`, `src/assembly_check.py web/*.glb`, render with
   `src/shoot.py`, **read the PNGs** (R7.1).

## Which styled parts are built on which base

| styled part(s) | base primitive |
|---|---|
| `floor_plain`, `floor_cracked`, `floor_large`, `floor_rock`, `floor_carpet`, `floor_mosaic`, `floor_grate` | `base_floor` (+ relief/raised layer) |
| `wall_straight`, `wall_rubble`, `wall_wood`, `wall_steel`, `wall_art`, `wall_window`, `wall_mossy`, `wall_pilaster`, `wall_niche`, `wall_crypt`, `wall_arch` | `base_wall` (+ style or opening) |
| `wall_long` | `base_wall_long` |
| `wall_corner` | `base_corner` |
| `door_jamb` / `door_leaf` | `base_door_double` + leaf |
| `door_single_jamb` / `door_single_leaf` | `base_door_single` + leaf |
| `fireplace` | `base_fireplace` |
| `dais` | `base_dais` |
| `stair` | `base_stair` |
| `wall_tiny` | special 1" base with a ½" wall on one half (center side magnet) — a variation, not a plain base; the plain edge is `base_wall_end` |

`vault_frame` / `vault_wheel`, props and nature do **not** have bases yet. If you
need themes for them, add `base_vault_frame`, `base_shelf`, `base_brazier`,
`base_tree`, etc. following the same rules.

## Rules that always apply

- **Read `docs/DESIGN-RULES.md`** before geometry, cite numbers (R1–R8).
- **Named clearances only** (`params.py`): no magic 0.25s.
- **Magnets:** hole = nominal magnet + clearance (R1.12); verify radial, depth and
  remaining wall.
- **Sliding/slotting:** ≥0.1 mm/side on the **full decorated envelope** (R2.9);
  decorative relief counts.
- **Spec:** verify bed footprint + height on the as-built mesh, not the params
  (R7.12).
- **Connectivity:** every part is one connected body (`body_count == 1`, R7.13);
  embed decorative adds ≥0.1–0.3 mm.
- **Verify:** rebuild, run gates, render multiple angles + bottom, and read them.

## Quick commands

```powershell
$env:TEMP="C:\code\dnd-map\tmp"; $env:TMP="C:\code\dnd-map\tmp"
$env:PLAYWRIGHT_BROWSERS_PATH="C:\code\dnd-map\.cache\ms-playwright"
.venv\Scripts\python.exe src\build.py
.venv\Scripts\python.exe src\assembly_check.py web\bases.glb --clearance 0.2
.venv\Scripts\python.exe src\assembly_check.py web\platform.glb --clearance 0
# serve, then:
.venv\Scripts\python.exe src\shoot.py bases.glb bases
.venv\Scripts\python.exe src\shoot.py platform.glb platform
# viewer: http://localhost:8177/?m=bases.glb  (and ?m=platform.glb)
```

`web/platform.glb` is the assembly demo: a 2×2 round (squircle), a 3×3 round
(squircle), and a 2×2 square platform. `verify_nature.py platform.glb
platform_demo --shoot` writes the blind kit; the blind guess is recorded in
`tmp/verify/platform_demo/blind/blind_verdict.md`.
