# Nature kit (Phase 2/3/5/6)

Standard 50.8 mm OpenForge floor tiles with nature patterns, plus a small set of
3D props. The flat patches are gone: moss, leaf litter and pebbles are now
**floor tiles**, not loose backings. Every tile is one watertight print body with
the standard 6 mm base, four corner magnets, and a pattern that wraps across the
tile edge.

- Source: `src/nature.py` (parametric; rebuild, never hand-edit STLs)
- Floor STLs: `stl/floor/floor_dirt.stl`, `floor_moss.stl`, `floor_leaf.stl`,
  `floor_gravel.stl`
- Prop STLs: `stl/nature/*.stl`
- Mixed scene: `web/nature.glb` (3x3 field, rotated variants)
- Repeat test: `web/nature_repeat.glb` (same-tile 2x2 blocks, seam check)
- Viewer: `http://localhost:<port>/?m=nature.glb` or `?m=nature_repeat.glb`
- Verification: `src/verify_nature.py` (see `docs/VERIFY-NATURE.md`)

## Floor tiles

| Part | Size (mm) | Pattern |
|---|---|---|
| `floor_dirt` | 50.8 x 50.8, 6 base / 7.8 top | periodic heightfield clods, ruts, cracks; 1.2 mm flock pits; three tuft pegs |
| `floor_moss` | 50.8 x 50.8, 6 base / 7.7 top | flagstone floor with moss cushions in the joints and on stone patches |
| `floor_leaf` | 50.8 x 50.8, 6 base / 6.5 top | stone slab with a dense fallen-leaf pattern in raised relief |
| `floor_gravel` | 50.8 x 50.8, 6 base / 7.6 top | periodic soil surface with embedded angular pebbles |

All four keep the standard magnet bores (Ø4.4 x 3.3 mm for a nominal 4.0 x 3.0 mm
magnet) and 0.8 mm of base wall. The patterns are generated with wrapped features
and periodic fields, so a 2x2 block of the **same** tile is seamless. The
`nature_repeat.glb` scene is the visual proof.

The colour is not the texture. `floor_dirt` has a real heightfield plus separate
clods and cut cracks; `floor_moss` is a stone floor with raised moss cushions;
`floor_leaf` has raised leaves and midribs; `floor_gravel` has raised stones. The
material families use a **height mask** only to tint the raised geometry (moss
green, leaf brown, pebble stone); the shape carries the read.

## 3D props

| Part | Size (mm) | Print orientation | Notes |
|---|---|---|---|
| `grass_tuft` | ~6 x 6 x 8 | root plug down | eight flat 0.8 mm blades, Ø2.6 mm blind socket |
| `bush` | ~19 x 16 x 17 | base down | overlapping lobes + displacement; outer lobes may want tree supports |
| `log` | 38 x 11 x 11 | flat half-log down | taper, bow, bark grooves, broken end, branch stub |
| `tree_trunk` | ~14 x 13 x 45 | root flare down | trunk + three self-supporting branches + Ø3.0 x 5.0 mm top peg |
| `tree_canopy` | ~28 x 28 x 22 | socket down | tiered conifer, Ø3.4 x 5.2 mm blind socket |

The tree is two pieces on purpose: the canopy prints socket-down, the trunk prints
upright, and both are easier to paint separately. The props live in `parts.glb`;
the `nature.glb` field is tiles-only so the patterns are not hidden.

## Interfaces

- **Tree:** trunk peg Ø3.0 x 5.0 mm; canopy socket Ø3.4 x 5.2 mm. That is
  0.2 mm/side radial clearance, per the project's sliding-fit rule. The canopy
  bottom rests on the trunk top; the peg locates it.
- **Tuft:** dirt-tile peg Ø2.4 x 1.0 mm; tuft socket Ø2.6 x 1.2 mm. That is
  0.1 mm/side radial clearance. The tuft is removable for painting or replacing.
- **Magnets:** all four nature floor tiles keep the standard OpenForge bores,
  Ø4.4 x 3.3 mm for a nominal 4.0 x 3.0 mm magnet, with 0.8 mm of base wall.
  Glue magnets after printing; do not print them at nominal size.
- **Flock pits:** 1.2 mm deep, 2.4-3.8 mm radius (4.8-7.6 mm wide); fill with
  PVA and static grass.

All interfaces are gated in `src/checks.py` (socket open, peg solid, clearance,
flat bed, tile footprint, magnet pockets). If you change a peg/socket, change the
check the same turn (R7.3).

## Print settings (starting point)

- 0.4 mm nozzle, 0.2 mm layers, 3 perimeters, 15% infill.
- Floor tiles print base-down with no supports; the pattern relief is shallow and
  the magnet bores are below the relief.
- No supports for `tree_trunk`, `tree_canopy`, `log`, or `grass_tuft` (the
  tiers/branches are under 45 deg from vertical; the half-log is flat).
- `bush` is the exception: the outer lobes overhang; use tree supports or accept
  a little droop on the underside.
- Print the canopy socket-down and the trunk root-flare-down. Print the tuft
  root-plug-down; the blind socket is open to the bed and needs no support.

## Painting and flocking

1. Prime grey; base-coat the dirt/stone/wood families from
   `docs/reference/nature/palette.json`.
2. Wash the recesses (cracks, flock pits, leaf midribs, mortar joints) with a
   dark brown or green wash; drybrush the raised clods, leaves, moss and stones.
3. Paint the canopy and trunk separately; assemble on the peg after the paint
   cures. A tiny drop of PVA on the peg is enough for a removable fit.
4. Fill the dirt-tile flock pits with PVA + static grass. Add tufts on the pegs
   after the grass dries.
5. The moss, leaf and gravel tiles are already relief; a wash + drybrush is
   enough. Real flock is only needed in the dirt tile's pits.

## Verification loop

```powershell
$env:TEMP="C:\code\dnd-map\tmp"; $env:TMP="C:\code\dnd-map\tmp"
$env:PLAYWRIGHT_BROWSERS_PATH="C:\code\dnd-map\.cache\ms-playwright"
.venv\Scripts\python.exe src\build.py

# mixed 3x3 field
.venv\Scripts\python.exe src\verify_nature.py nature.glb nature_tiles --shoot

# same-tile 2x2 blocks: the seam/repeat proof
.venv\Scripts\python.exe src\verify_nature.py nature_repeat.glb nature_repeat --shoot

# one floor tile (use the GLB node name)
.venv\Scripts\python.exe src\verify_nature.py nature.glb t_moss `
  --target floor_moss_01 --isolate --material auto --shoot

# assembly gates: no whitelist needed for the tiles-only scenes
.venv\Scripts\python.exe src\assembly_check.py web\nature.glb --clearance 0
.venv\Scripts\python.exe src\assembly_check.py web\nature_repeat.glb --clearance 0

# beauty pass (Phase 5)
$env:SHOOT_BEAUTY="1"
.venv\Scripts\python.exe src\shoot.py nature.glb beauty
```

Node names matter: the 3x3 field uses `floor_dirt_00`..`_22`; the repeat scene
uses `floor_moss_00` etc. A single floor tile is a square, so its isolated
silhouette score is low by design; judge the macro and the repeat field.

## Known limits

- The isolated floor-tile silhouette is a square; the verifier's silhouette score
  is not meaningful for a single tile. The repeat scenes are the acceptance.
- The patterns are intentionally periodic; the verifier's `repetition` metric
  prefers mixed content, which is why `nature.glb` rotates and mixes variants.
- The dirt tile carries functional flock pits and tuft pegs; they are part of the
  tile, not a separate scatter prop.
- The canopy is a stylized conifer, not a botanical tree; a deciduous canopy is a
  future variant. The bush and canopy are smooth between lobes/tiers.
- The tree and tuft are removable; the bush/log are glue-in props.
