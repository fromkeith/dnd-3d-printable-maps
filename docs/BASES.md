# Base primitives — start here for any new piece

A **base** is the unstyled functional primitive for one OpenForge-compatible part:
the envelope, the connectors (magnet pockets / door slots / window or firebox
openings) and **nothing else**. No ashlar, planks, rivets, moss, runes or paint-level
relief. A theme is `base + style pass`; a new piece type is usually a base plus a
functional opening.

Source of truth:

- `src/bases.py` — the 20 base builders.
- `src/params.py` — every dimension/clearance (one surface, R8.2).
- `src/geo.py` — shared primitives the bases use (`wall_body`, `magnet_cutters`,
  `box`, `cyl`, `frustum`, `prism_xz`, `cyl_axis`, boolean wrappers).
- `src/checks.py` — `_check_bases()` gates every base the same way as styled parts.
- `src/build.py` — `BASES` registry, `bases_catalog()`, exports.
- `web/bases.glb` — live base catalog. `stl/bases/*.stl` — one STL per base.
- `src/materials.py` — the `base_primitive` family gives bases a neutral grey.

## The 20 bases

| base | bed footprint | height | connectors / openings |
|---|---|---|---|
| `base_floor` | 50.8 × 50.8 | 6.0 | 4 edge magnets (one per edge, z=3) |
| `base_floor_half` | 50.8 × 25.4 | 6.0 | 10 × 5 ft floor: 4 edges; long edges also get ±12.7 pockets to mate with two 5 × 5 ft tiles |
| `base_floor_small` | 25.4 × 25.4 | 6.0 | 5 × 5 ft floor: one magnet per edge |
| `base_bridge_mid_5` | 25.4 × 28.6 | 8.6 | 5 ft wide × 5 ft span, one centre magnet per span end; 25.4 clear deck, 1.6 walls outside |
| `base_bridge_end_5` | 12.7 × 33.4 | 12.0 | 2.5 ft abutment end: span magnet, two shore piers, splayed wings; two ends = 5 ft |
| `base_bridge_mid_10` | 25.4 × 54.0 | 8.6 | 10 ft wide × 5 ft span, 3 span magnets (0, ±12.7); 50.8 clear deck |
| `base_bridge_end_10` | 12.7 × 58.8 | 12.0 | 2.5 ft abutment end: 3 span magnets, two piers, splayed wings |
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

The **10 × 5 ft** and **5 × 5 ft** entries are plain base floors. The styled floor
catalog (`floor_plain`, `floor_cracked`, `floor_mosaic`, ...) still ships at the
2 × 2 size; the new sizes are the printable plain pieces and the start point for
sized styled variants.

### Bridge kit (2.5 ft ends, 5 ft middles)

Any span is **one end + N middles + one end**: **two ends alone = 5 ft**, and each
middle adds 5 ft (end + middle + end = 10 ft, and so on). Widths are the **clear
deck**: `_5` = 5 ft (25.4 mm), `_10` = 10 ft (50.8 mm). A 1.6 mm side wall sits
*outside* the clear deck, so a 25 mm mini base still stands on the deck; the
overall bed is 28.6 / 54.0 mm wide and the curb lip rises 2.6 mm above the deck.

- **Deck top = 6 mm**, the same plane as `base_floor`, so a bridge butt-joins a
  floor tile at either shore with no step.
- **Span magnets:** one centre pocket per 25.4 mm span end. The 10 ft pieces get a
  row of **three** pockets (0, ±12.7 mm), and `base_floor_half` gets the same row
  on its long edges, so a 10 ft bridge mates with one 10 × 5 tile, one 2 × 2 tile,
  or an adjacent pair of 5 × 5 tiles.
- **End pieces** add a raised pier and a splayed abutment wing on each side at the
  shore; middles are plain repeatable spans.
- **Side walls run full height (z=0)**, so the deck and walls are one solid with
  no overhang. The end wings are vertical plan triangles on the bed, also no
  overhang.

`web/bridge.glb` shows a 25 ft × 5 ft bridge and a 15 ft × 10 ft bridge, each with
the matching shore floor tiles.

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
| `wall_straight`, `wall_rubble`, `wall_wood`, `wall_steel`, `wall_art`, `wall_window`, `wall_mossy`, `wall_pilaster`, `wall_niche`, `wall_crypt`, `wall_arch` | `base_swall_2x1` (+ style or opening) |
| `wall_long` | `base_swall_3x1` |
| `wall_tiny` | `base_swall_1x1` (the surface covers the whole 1 in top: a ½ in wall + a floor-level apron) |
| `wall_corner` | **still one-piece** (`base_corner` shape, own base band + bores) — see below |
| `door_jamb` / `door_leaf` | `base_door_double` + leaf |
| `door_single_jamb` / `door_single_leaf` | `base_door_single` + leaf |
| `fireplace` | `base_fireplace` |
| `dais` | `base_dais` |
| `stair` | `base_stair` |

### Two-part styled walls (migrated)

Every straight styled wall is a **SURFACE**, not a whole tile: it slides onto
`base_swall_<n>x1`, which carries the flex sockets and the dovetail rib. The
surface has no connector or magnet bore of its own.

- **Frame:** the decoration is still authored in the old one-piece frame (base
  band 0..6, wall above). `geo.as_wall_surface()` lifts the decorated body one
  surface thickness (`SURFACE_H`) so its visible field starts at the **finished
  floor plane** (`TILE_TOTAL`), cuts the old base band away at `BASE_H`, and cuts
  the shared locating groove. Nothing is retyped, so a style pass converts with a
  two-line change (R8.1).
- **Height:** foot at `BASE_H` (6.0), foot band 6→11 is plain (it sits beside the
  floor), decorated field 11→35.6, top **36.4** = `TILE_TOTAL + WALL_H`, level
  with `template_wall_*`.
- **Joint:** the groove is cut by `geo.wall_surface_groove()`, the same cutter
  `bases.separate_wall()` uses — open at +X, closed at the -X stop end. The
  nominal pose overlaps the rib by 1.26 mm3 at the stop end (the groove closes
  0.2 mm before the rib ends); that is the printed template's seat, budgeted as
  `checks.STOP_SEAT_MM3`, so `assembly_check` needs
  `--allow base_wall_<x>:wall_<x>` for a wall demo.
- **Print pose:** exported in the assembled pose, standing on its 12.7 mm foot
  (bottom at `z = BASE_H`), like `template_wall_*`; the slicer drops it.
- **Demos:** `build.place_wall()` stamps surface + base together (by origin, not
  bbox — decoration may bulge past the base) and derives the base from the
  as-built length. `web/walls.glb` shows every pair plus one exploded joint.

### Why `wall_corner` is not converted yet

The corner is an **L** (63.5 × 63.5, arms 12.7 wide). A rigid L surface cannot
slide onto a rigid L base along a straight line: the second arm would have to
sweep through the base's second arm. It needs its own `base_corner_l` and a
different joint, not a variation of `base_swall_*`:

- **recommended:** a **drop-on** corner — two mitred ribs on the L base and two
  matching grooves in the surface that are open at the **bottom** (drop straight
  down, glue + gravity retain; XY located by the ribs). The base also needs
  flex sockets on its **two inner (floor-facing) faces**, 2 per 50.8 edge,
  aligned with the wrapped 2x2 tile's socket pitch.
- **alternative:** a slide-on corner with a real rib on one arm only and a flat
  seat on the other (locates and holds lift along one arm, glue along the other),
  which keeps the slide-on insertion path.

Either way the corner's arm-end and inner-face horizontal bores (the legacy
Ø5 × 3 system) go away with its base band. Until then `wall_corner` is the only
one-piece wall and stands 5 mm shorter than the surfaces in the demos.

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
