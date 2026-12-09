# Nature kit (Phase 2/3/5/6)

Standard 50.8 mm OpenForge floor tiles with nature patterns, plus a small set of
3D props. The old flat patches are gone: moss, maple-leaf litter and pebbles are
**floor tiles**, not loose backings. Every tile is one watertight print body with
the standard 6 mm base, four corner magnets, a clean 1.5 mm flat border, and a
pattern that wraps across the tile edge.

- Source: `src/nature.py` (parametric; rebuild, never hand-edit STLs)
- Floor STLs: `stl/floor/floor_dirt.stl`, `floor_moss.stl`, `floor_maple.stl`,
  `floor_gravel.stl`
- Prop STLs: `stl/nature/*.stl`
- Mixed scene: `web/nature.glb` (3x3 field, rotated variants)
- Repeat test: `web/nature_repeat.glb` (same-tile 2x2 blocks, seam check)
- Viewer: `http://localhost:<port>/?m=nature.glb` or `?m=nature_repeat.glb`
- Verification: `src/verify_nature.py` + the required blind sub-agent
  (`docs/AGENT-LOOP.md`)

## Floor tiles

| Part | Size (mm) | Pattern |
|---|---|---|
| `floor_dirt` | 50.8 x 50.8, 6 base / 7.35 top | loose soil: periodic heightfield, clods, crumbs, embedded faceted stones, flat border |
| `floor_moss` | 50.8 x 50.8, 6 base / 7.73 top | flagstone floor with moss cushions in the joints and on stone patches |
| `floor_maple` | 50.8 x 50.8, 6 base / 7.9 top | whole-tile maple-leaf carpet: dark leaf mat + 3D serrated maple leaves with stems/veins |
| `floor_gravel` | 50.8 x 50.8, 6 base / 7.44 top | periodic soil surface with embedded angular pebbles |

All four keep the standard magnet bores (4.4 x 3.3 mm for a nominal 4.0 x 3.0 mm
magnet) and 0.8 mm of base wall. The patterns are generated with wrapped features
and periodic fields, so a 2x2 block of the **same** tile is seamless. The
`nature_repeat.glb` scene is the visual proof.

The colour is not the texture. `floor_dirt` has a real heightfield, clods, crumbs
and embedded stones; `floor_moss` is a stone floor with raised moss cushions;
`floor_maple` is a full leaf carpet with stems and veins; `floor_gravel` has raised
stones. The material families use a **height mask** only to tint raised geometry
(moss green, leaf orange, pebble stone); the shape carries the read.

**Maple tile:** the top is a dark leaf-coloured mat covered edge-to-edge by
overlapping maple leaves (serrated palmate lobes, visible stems, one midrib and
four laterals per leaf). It is a standard tile, not a scatter insert.

**Dirt tile:** loose soil with no tuft pegs, pads or flock pits. It is a playable
floor surface; the tuft prop is glued or removable on a separate planter if you
add one. The border is flat so neighbours butt cleanly.

## 3D props

| Part | Size (mm) | Print orientation | Notes |
|---|---|---|---|
| `grass_tuft` | ~6 x 6 x 8 | root plug down | eight flat 0.8 mm blades, 2.6 mm blind socket (glue-in or add a peg) |
| `bush` | ~19 x 16 x 17 | base down | overlapping lobes + displacement; outer lobes may want tree supports |
| `log` | 38 x 11 x 11 | flat half-log down | taper, bow, bark grooves, broken end, branch stub |
| `tree_trunk` | ~14 x 13 x 45 | root flare down | trunk + three self-supporting branches + 3.0 x 5.0 mm top peg |
| `tree_canopy` | ~28 x 28 x 22 | socket down | tiered conifer, 3.4 x 5.2 mm blind socket |

The tree is two pieces on purpose: the canopy prints socket-down, the trunk prints
upright, and both are easier to paint separately. The props live in `parts.glb`;
the `nature.glb` field is tiles-only so the patterns are not hidden.

## Interfaces

- **Tree:** trunk peg 3.0 x 5.0 mm; canopy socket 3.4 x 5.2 mm. That is
  0.2 mm/side radial clearance, per the project's sliding-fit rule. The canopy
  bottom rests on the trunk top; the peg locates it.
- **Tuft:** blind 2.6 x 1.2 mm socket in the root plug. The tuft is now a glue-in
  prop (or add a 2.4 mm peg to a separate planter); there is no peg on the dirt
  floor tile.
- **Magnets:** all four nature floor tiles keep the standard OpenForge bores,
  4.4 x 3.3 mm for a nominal 4.0 x 3.0 mm magnet, with 0.8 mm of base wall.
  Glue magnets after printing; do not print them at nominal size.
- **Borders:** all four tiles have a flat 1.5 mm margin so the patterned relief
  does not overrun the edge and neighbours butt cleanly.

All interfaces are gated in `src/checks.py` (socket open, clearance, flat bed,
tile footprint, magnet pockets). If you change an interface, change the check the
same turn (R7.3).

## Print settings (starting point)

- 0.4 mm nozzle, 0.2 mm layers, 3 perimeters, 15% infill.
- Floor tiles print base-down with no supports; the border is flat and the magnet
  bores are below the relief.
- No supports for `tree_trunk`, `tree_canopy`, `log`, or `grass_tuft` (the
  tiers/branches are under 45 deg from vertical; the half-log is flat).
- `bush` is the exception: the outer lobes overhang; use tree supports or accept
  a little droop on the underside.
- Print the canopy socket-down and the trunk root-flare-down. Print the tuft
  root-plug-down; the blind socket is open to the bed and needs no support.

## Painting and flocking

1. Prime grey; base-coat the dirt/stone/wood families from
   `docs/reference/nature/palette.json`.
2. Wash the recesses (soil hollows, leaf midribs, mortar joints, bark grooves)
   with a dark brown or green wash; drybrush the raised clods, leaves, moss and
   stones.
3. Paint the canopy and trunk separately; assemble on the peg after the paint
   cures. A tiny drop of PVA on the peg is enough for a removable fit.
4. Glue tufts onto the dirt tile or a separate planter; there is no floor peg.
5. The moss, maple and gravel tiles are already relief; a wash + drybrush is
   enough. Real flock is optional scatter, not required by the tile.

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
.venv\Scripts\python.exe src\verify_nature.py nature.glb t_maple `
  --target floor_maple_02 --isolate --material auto --shoot

# assembly gates: no whitelist needed for the tiles-only scenes
.venv\Scripts\python.exe src\assembly_check.py web\nature.glb --clearance 0
.venv\Scripts\python.exe src\assembly_check.py web\nature_repeat.glb --clearance 0

# beauty pass (Phase 5)
$env:SHOOT_BEAUTY="1"
.venv\Scripts\python.exe src\shoot.py nature.glb beauty
```

Node names matter: the 3x3 field uses `floor_dirt_00`..`_22`; the repeat scene
uses `floor_maple_00` etc. A single floor tile is a square, so its isolated
silhouette score is low by design; judge the macro and the repeat field.

**Blind verifier (required):** `verify_nature.py` writes
`tmp/verify/<tag>/blind/img1..3.png` and `blind_prompt.md`. A fresh sub-agent gets
only those files and "this is a 3D-printable D&D tile"; it must guess the object
and purpose before scoring, then be interrogated. The final reads for this kit:
the maple tile was guessed as a **maple-like fallen-leaf / leaf-litter floor
tile** (object and purpose correct; 9/12), and the dirt tile as a **rough natural
ground floor tile with embedded stones** (correct, 10/12). The full guesses are in
the `blind_verdict.md` files; the blind feedback drove the leaf density/thickness,
the vein/border clearance and the stone/border pass.

## Known limits

- The isolated floor-tile silhouette is a square; the verifier's silhouette score
  is not meaningful for a single tile. The repeat scenes are the acceptance.
- The maple blind read is **maple-like leaf litter** (9/12); the leaves are
  deliberately overlapped to make a full leaf carpet. The remaining blind fixes
  are to inset the leaf field from the rim and clip the raised veins to each leaf
  footprint; the current geometry is one body and prints at 3.1% overhang.
- The dirt tile is loose soil with embedded stones and a flat 1.5 mm border; it
  has no tuft pegs or flock pits. Tufts are glue-in props.
- The canopy is a stylized conifer, not a botanical tree; a deciduous canopy is a
  future variant. The bush and canopy are smooth between lobes/tiers.
- The tree is removable; the tuft/bush/log are glue-in props.
