# Base primitives — start here for any new piece

A **base** is the unstyled functional primitive for one OpenForge-compatible part:
the envelope, the connectors (magnet pockets / door slots / window or firebox
openings) and **nothing else**. No ashlar, planks, rivets, moss, runes or paint-level
relief. A theme is `base + style pass`; a new piece type is usually a base plus a
functional opening.

Source of truth:

- `src/bases.py` — the base builders.
- `src/params.py` — every dimension/clearance (one surface, R8.2).
- `src/geo.py` — shared primitives the bases use (`wall_body`, `magnet_cutters`,
  `box`, `cyl`, `frustum`, `prism_xz`, `cyl_axis`, boolean wrappers).
- `src/checks.py` — `_check_bases()` gates every base the same way as styled parts.
- `src/build.py` — `BASES` registry, `bases_catalog()`, exports.
- `web/generic.glb` — live base catalog. `sets/generic/stl/*.stl` — one STL per base.
- `src/materials.py` — the `base_primitive` family gives bases a neutral grey.

## The bases

| base | bed footprint | height | connectors / openings |
|---|---|---|---|
| `base_floor` | 50.8 × 50.8 | 6.0 | 4 edge magnets (one per edge, z=3); also the raised dais/platform frame — a raised floor is a floor replacement |
| `base_floor_half` | 50.8 × 25.4 | 6.0 | 10 × 5 ft floor: 4 edges; long edges also get ±12.7 pockets to mate with two 5 × 5 ft tiles |
| `base_floor_small` | 25.4 × 25.4 | 6.0 | 5 × 5 ft floor: one magnet per edge |
| `base_floor_4x1` | 101.6 × 25.4 | 6.0 | 20 × 5 ft floor: 10 flex sockets at the inch pitch (catalog size, not the bridge's base) |
| `base_stair` | 50.8 × 50.8 | 31.4 | no magnets (rests on a floor tile) |
| `base_platform_corner_round` | 50.8 × 50.8 | 6.0 | round-corner tile: filleted outer corner, 6 derived flex sockets on the straight edges |

The **one-piece `base_wall` / `base_wall_long` / `base_wall_half` /
`base_wall_end` frames are removed** (R8.1, and all dovetail variants with
them): a straight wall is a *surface* on
`base_swall_<n>x1`, so the old full-height wall bodies with the legacy
horizontal Ø5 × 3 mm bore have no consumer and were removed with their builders,
gates and STLs. `base_corner` went with the corner piece (a corner is two
straight walls), and `base_fireplace` with the hearth conversion (a hearth is a
wall surface on `base_swall_2x1`). The plain wall surface is
`template_wall_1x1..4x1` (from `sets/template/src/build_templates.py`, loaded
through the `src/build_templates.py` shim); the former `swall_*`
duplicate export was retired, so there is one wall family, not two.

The **10 × 5 ft** and **5 × 5 ft** entries are plain base floors. The styled floor
catalog (`floor_plain`, `floor_cracked`, `floor_mosaic`, ...) still ships at the
2 × 2 size; the new sizes are the printable plain pieces and the start point for
sized styled variants.

**Doors, windows and the hearth have no base of their own.** A doorway, window
or hearth is a full-height wall, and a base is a 6 mm connector frame, so all
are wall **surfaces** on `base_swall_2x1` (`door_jamb`, `door_single_jamb`,
`window_square`, `fireplace`); the door leaf is the separate moving part. The
old `base_door_double` / `base_door_single` / `base_window_square` /
`base_fireplace` were one-piece walls with the legacy horizontal bore and are
gone.

### Bridge kit (decks on standard floor bases)

**A bridge deck is a floor tile with kerbs.** It carries no connector of its own:
the deck is a **SURFACE** glued to a standard floor base, so the span joins are
that base's own flex sockets (one per inch of edge) and the old hand-rolled rows
of Ø5 × 3 bores at 0 / ±12.7 are gone with `bases._bridge`.

- **One 5 ft grid cell per piece** (`BRIDGE_LEN`), width the **clear deck**:
  `_5` = 5 ft (25.4 mm) on `base_floor_small` (25.4 × 25.4); `_10` = 10 ft
  (50.8 mm) on `base_floor_half` (50.8 × 25.4, turned so the long side runs
  across the deck). The base is derived from the as-built clear width
  (`bases.bridge_base_name`, R8.1) — 1 inch of deck = 1 inch of base, never a
  hand-kept table. The next base size up would leave a bare connector-frame
  apron outside the kerbs, so the deck's width is the base's width.
- **Deck top = `TILE_TOTAL` (11.0)**, the finished floor plane, so a bridge
  butt-joins a floor tile at either shore with no step. The kerbs rise
  `BRIDGE_CURB_H` (2.6 mm) above the deck; the end piers rise 6 mm.
- **Kerbs sit 1.6 mm outside the clear deck**, exactly as authored, so a 25 mm
  mini base still stands on the walkway. The deck plate itself is exactly the
  base's width (the sockets stay trapped under it) and the **kerbs overhang the
  base edge by 1.6 mm** on each long side — the one place a deck surface is
  wider than its base.
- **Ends** add a raised pier and a splayed abutment wing on each side at the
  shore; middles are plain repeatable cells. The wings reach `BRIDGE_WING`
  (4.0 mm) outside the clear deck, i.e. **4 mm past the base edge**: the wing
  overhang is the widest part of the piece (bed footprint 33.4 / 58.8 mm, versus
  28.6 / 54.0 for a middle).
- **Span arithmetic is the floor grid:** two ends alone = 2 cells (10 ft), each
  middle adds one cell (5 ft). 25 ft × 5 ft = 2 ends + 3 middles;
  15 ft × 10 ft = 2 ends + 1 middle.
- **Print:** the deck surface prints flat on its walkway face (foot at
  `BASE_H`; the slicer drops it), with the kerbs/pier/wings standing beside it
  on the plate — vertical walls, no overhang (R1.2). The base prints as any
  floor base. Magnets go in before the deck is glued on.

`web/bridge.glb` shows the 25 ft × 5 ft and the 15 ft × 10 ft bridge, each
landing on a 2 × 2 plain floor tile (base + surface) at both shores, so the deck
can be read flush with the finished floor plane.

### Raised platform + dais set

A raised floor is **two printed pieces like every other tile**: a 6 mm connector
base plus a **surface** (`platform`, `platform_corner_round`, `dais`) that closes
the sockets. The square positions use **`base_floor`** — a raised floor replaces a
floor tile, so the square frame is the same connector (the former `base_dais` /
`base_platform` were duplicate registrations of it and are gone); the round-corner
base is the one genuinely different piece and is the corner tile.

The rise is measured from the **finished floor plane** (`TILE_TOTAL` = 11.0), not
from the bed: every raised surface stands **12.7 mm above a neighbouring floor**,
so its top is at **23.7**. The surface's foot is still on the base top (6.0) — the
band 6…11 is the plain floor-level foot — and the gate measures the declared
12.7 from `TILE_TOTAL` (`checks.surface_height_ok`).

- **square platform:** all N×M positions use `base_floor` + `platform`;
- **round platform:** four `base_platform_corner_round` +
  `platform_corner_round` corners, `base_floor` + `platform` for every other
  position;
- **every tile carries flex sockets on all four edges**, including the outer
  edges, so the platform can butt and magnet to base floors/walls and to other
  platform tiles.

**Round corners use a fixed 25.4 mm outer-corner fillet.** The fillet is a quarter
arc tangent to both outer sides, so the sides stay straight where the sockets
are; the two inch segments the arc consumes carry no socket, which is why the
round-corner base has **6 sockets, not 8**. A **2×2 round** platform is
effectively a circle (four quarter arcs); a **3×3 round** platform is a rounded
square with the same corner radius. The **square** option works at any size. The
practical minimum for a round platform is 2×2 (four corners); a 1×2/1×N strip
cannot have four distinct corners. The dais is the same construction with a
decorated top (chamfer, rune border, token recess).

Spec constants: 25.4 mm grid, 50.8 mm 2×2 tile, 6 mm base, 12.7 mm wall,
31.4 mm wall height, 23.7 mm raised-floor top. Magnets: the **OpenForge 2.0 flex
socket** — 6.00 × 6.00 mm vertical pocket, open at the top face, one per inch of
edge, 1.00 mm flex wall and 1.00 mm floor plus the 1.80 × 3.90 push-out window
(`docs/OPENFORGE-SPEC.md`). Sliding fit: ≥0.1 mm/side on the full decorated
envelope (the wide door channel is 5.0 mm).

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
    """A new wall theme: the plain glued wall surface + shallow face veining."""
    m = bases.separate_wall(P.TILE)             # rides base_swall_2x1
    cuts = []
    # grooves only on the free face, above the plain floor-level foot band
    for z in (16.0, 24.0):
        cuts.append(geo.box(-24, 24, P.WALL_BASE_D / 2 - 0.5,
                            P.WALL_BASE_D / 2 + 1, z, z + 0.6))
    return geo.difference([m, geo.union(cuts, engine="manifold")], engine="manifold")
```

For a **new piece type** with a functional opening, start from the plain surface
and only add the opening (and any matching leaf/insert as its own part):

```python
def wall_arrow_slit():
    m = bases.separate_wall(P.TILE)             # rides base_swall_2x1
    slit = geo.box(-2, 2, -P.WALL_BASE_D / 2 - 1, P.WALL_BASE_D / 2 + 1, 12, 26)
    return geo.difference([m, slit], engine="manifold")
```

## Wiring a new base into the project

1. Add the builder to `src/bases.py`.
2. Register it in `BASES` in `src/build.py` (it then exports to
   `sets/generic/stl/` and
   appears in `web/generic.glb` automatically).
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
| corner | **not a piece**: two straight walls meeting at 90° on the grid (`geo.corner_arms`) |
| `door_jamb` / `door_leaf` | `base_swall_2x1` + leaf (the leaf is a separate moving part) |
| `door_single_jamb` / `door_single_leaf` | `base_swall_2x1` + leaf |
| `window_square` | `base_swall_2x1` (16 × 16 clear opening, sill 5 above the floor) |
| `vault_frame` | `base_swall_2x1` (round 25 bore + back lip; prints lying on its back) |
| `fireplace` | `base_swall_2x1` (hearth = a wall surface, 16 mm body over the 12.7 mm base) |
| `dais` | `base_floor` (raised floor: top 23.7) |
| `platform` / `platform_corner_round` | `base_floor` / `base_platform_corner_round` (top 23.7) |
| `stair` | `base_stair` |
| `bridge_mid_5` / `bridge_end_5` | `base_floor_small` (5 ft clear deck, kerbs outside it) |
| `bridge_mid_10` / `bridge_end_10` | `base_floor_half` (10 ft clear deck, kerbs outside it) |

### Two-part styled walls (migrated)

Every straight styled wall is a **SURFACE**, not a whole tile: it drops onto
`base_swall_<n>x1`, which carries the flex sockets and two low locating bosses,
and is glued. The surface has no connector or magnet bore of its own.

- **Frame:** the decoration is still authored in the old one-piece frame (base
  band 0..6, wall above). `geo.as_wall_surface()` lifts the decorated body one
  surface thickness (`SURFACE_H`) so its visible field starts at the **finished
  floor plane** (`TILE_TOTAL`), cuts the old base band away at `BASE_H`, and cuts
  the two blind locating pockets in its foot. Nothing is retyped, so a style pass converts with a
  two-line change (R8.1).
- **Height:** foot at `BASE_H` (6.0), foot band 6→11 is plain (it sits beside the
  floor), decorated field 11→35.6, top **36.4** = `TILE_TOTAL + WALL_H`, level
  with `template_wall_*`.
- **Joint (SPEC v2):** the pockets are cut by `geo.wall_locate_pockets()`, the
  same cutter `bases.separate_wall()` uses, and the matching Ø3.0 × 1.0 bosses
  stand on `base_swall_<n>x1` at the same X/Y. The wall drops **straight down**
  (no slide, no undercut, no tunnel) onto the base top; 0.2 mm/side radial and
  0.2 mm vertical clearance locate it for gluing with zero interference at the
  seat. `checks._wall_fit_gate` gates the seat, the straight drop path, and that
  a 0.35 mm shift really digs into a boss — same for every template and styled
  wall.
- **Print pose:** exported in the assembled pose, standing on its 12.7 mm foot
  (bottom at `z = BASE_H`), like `template_wall_*`; the slicer drops it. The
  locating pockets are open to the bed, so they need no supports.
- **Demos:** `build.place_wall()` stamps surface + base together (by origin, not
  bbox — decoration may bulge past the base) and derives the base from the
  as-built length. `web/walls.glb` shows every pair plus one exploded joint.

### Corners are two straight walls

There is no corner piece. A corner is formed by **two straight walls meeting at
90 degrees on the grid**: one 2 in base butts its end face against the other's
side face (the inside corner becomes a small post), and both arms carry the
normal `base_swall_2x1` glued locating-boss joint. `geo.corner_arms()` owns that layout, so
the demos (`web/wrap.glb`, `web/assembly.glb`) and `checks.py` cannot drift
apart. The former one-piece `wall_corner` + `base_corner` are retired.

`vault_wheel` (the round door's moving part) and props do **not** have
bases. If you need themes for them, add `base_shelf`, `base_brazier`,
`base_tree`, etc. following the same rules. The vault frame itself is a wall
surface: it prints lying on its **back** (`build.PRINT_ROT`) so the round bore is
a vertical hole with no overhang, while its exported pose stays standing on its
base like every other wall.

## Rules that always apply

- **Printer detail floor:** Bambu Lab A1 mini, **0.4 mm nozzle** (0.20 mm reference
  layers): detail below 0.6 mm (R1.1) does not survive printing, and shallow
  relief below ~0.20 mm reads only as a step. Author all tile relief to that floor.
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
.venv\Scripts\python.exe src\assembly_check.py web\generic.glb --clearance 0.2
.venv\Scripts\python.exe src\assembly_check.py web\platform.glb --clearance 0
# serve, then:
.venv\Scripts\python.exe src\shoot.py generic.glb bases
.venv\Scripts\python.exe src\shoot.py platform.glb platform
# viewer: http://localhost:8177/viewer_glb.html?m=generic.glb  (and ?m=platform.glb)
```

`web/platform.glb` is the assembly demo: a 2×2 round (a true circle of four
quarter arcs), a 3×3 round (rounded square), and a 2×2 square platform, each as
its connector base + surface pair. `verify_nature.py platform.glb
platform_demo --shoot` writes the blind kit; the blind guess is recorded in
`tmp/verify/platform_demo/blind/blind_verdict.md`.
