# Nature kit (Phase 2/3/5/6)

Standard 50.8 mm OpenForge floor tiles with nature patterns, plus a small set of
3D props. The old flat patches are gone: moss, maple-leaf litter and pebbles are
**floor tiles**, not loose backings. Every tile is one watertight print body with
the standard 6 mm base, four corner magnets, a clean border, and a pattern that
wraps across the tile edge.

**Reworked on the base primitive + blind-read loop.** Every nature floor tile now
starts from `bases.floor_base()` (the same 50.8 x 50.8 x 6 envelope and the
OpenForge 5.0 x 3.0 magnet bores as the architectural floor base) and adds relief;
`floor_moss` passes that base into `geo.floor_tile(base=...)` for its flagstone
pattern. The props and tiles were re-read by a fresh blind sub-agent (rules R1.13 /
R7.14) and the forms were changed where the read was wrong. The tree is verified
**assembled** (`tree.glb`, trunk + canopy) because the two parts alone are
components, not the
object. See the blind-read table below.

- Source: `sets/nature/src/nature.py` (parametric; loaded through the
  `src/nature.py` shim; rebuild, never hand-edit STLs)
- Floor STLs: `sets/nature/stl/floor_dirt.stl`, `floor_moss.stl`, `floor_maple.stl`,
  `floor_gravel.stl`
- Prop STLs: `sets/nature/stl/*.stl`
- Mixed scene: `web/nature_field.glb` (3x3 field, rotated variants)
- Repeat test: `web/nature_repeat.glb` (same-tile 2x2 blocks, seam check)
- Theme-set catalogue: `web/nature.glb` (one node per part; table in
  `sets/nature/README.md`, rulebook `docs/SETS.md`)
- Viewer: `http://localhost:<port>/viewer_glb.html?m=nature_field.glb` or
  `?m=nature_repeat.glb`
- Verification: `src/verify_nature.py` + the required blind sub-agent
  (`docs/AGENT-LOOP.md`)

## Floor tiles

| Part | Size (mm) | Pattern |
|---|---|---|
| `floor_dirt` | 50.8 x 50.8, 6 base / ~7.4 top | loose soil: periodic heightfield, clods, crumbs, embedded rounded stones, flat border |
| `floor_moss` | 50.8 x 50.8, 6 base / ~8.4 top | flagstone floor with a **fused, lobed moss carpet** (metaball mat) in the joints and patches |
| `floor_maple` | 50.8 x 50.8, 6 base / ~7.9 top | whole-tile maple-leaf carpet: leaf mat + serrated leaves with stems and **per-leaf veins** |
| `floor_gravel` | 50.8 x 50.8, 6 base / ~7.9 top | shallow soil bed packed with dense, faceted gravel pebbles |

All four keep the standard magnet bores (OpenForge **5.0 x 3.0 mm**, which takes
5x3, 5x2, 4x3 and 4x2 mm magnets) and the 0.5 mm OpenForge base skin, inherited
from `bases.floor_base()`. The patterns
are generated with wrapped features and periodic fields, so a 2x2 block of the
**same** tile is seamless. The `nature_repeat.glb` scene is the visual proof.

The colour is not the texture. `floor_dirt` has a real heightfield, clods, crumbs
and embedded stones; `floor_moss` is a stone floor with a **continuous fused moss
mat** (one metaball mass with a fine irregular top, not separate pebbles);
`floor_maple` is a full leaf carpet with stems and per-leaf veins; `floor_gravel`
is a shallow soil bed packed with faceted stones. The material families use a
**height mask** only to tint raised geometry; the shape carries the read.

**Moss tile:** the green is a **fused carpet**, not separate round cushions. The
old squashed spheres read as rubble/pebbles in the blind pass; the new metaball
mat is one connected, lobed surface with small high-frequency bumps, embedded
into the flagstone joints. It is still a standard tile with the base magnet bores.

**Maple tile:** the top is a dark leaf-coloured mat covered edge-to-edge by
overlapping maple leaves (serrated palmate lobes, visible stems, one midrib and
four laterals per leaf). Each leaf's veins are clipped to **that leaf's own
footprint**, so no vein bridges the gap to a lower leaf. The border is 2.0 mm.

**Dirt tile:** loose soil with rounded embedded stones (no focal "egg" cluster),
no tuft pegs, pads or flock pits. It is a playable floor surface; the tuft prop is
glued or removable on a separate planter if you add one. The border is flat so
neighbours butt cleanly.

**Gravel tile:** a shallow soil heightfield (reduced to ~30% relief) packed with
dense, small, faceted pebbles (randomly rotated). It has no raised standing pad:
the earlier pad read as an unexplained plinth in the blind pass. The tile is a
rubble/scree ground tile.

## 3D props

| Part | Size (mm) | Print orientation | Notes |
|---|---|---|---|
| `grass_tuft` | ~6 x 6 x 8 | root plug down | eight **lanceolate, ribbed** 1.0 mm blades with rounded >=0.6 mm tips, flared root, 2.6 mm blind socket |
| `bush` | ~22 x 20 x 18 | root skirt down | Taubin-smoothed fused lobes on a ~40 deg root mound; no thin neck or separate base disc |
| `log` | ~39 x 14 x 12 | flat chord bed down | **full round** fallen log (a half-round reads as a boat hull), irregular bark, four tapered jagged branch stubs, burl knot |
| `tree_trunk` | ~14 x 13 x 45 | root flare down | tapered round root flare + 4 root fins, tapered limbs with twig tips, 3.0 x 5.0 mm canopy peg |
| `tree_canopy` | ~26 x 26 x 22 | socket down | monotonic self-supporting conifer with a lobed profile, blunt apex, 3.4 x 5.2 mm blind socket |
| `tree` (assembly) | ~26 x 26 x 62 | n/a | `web/tree.glb`: canopy seated on the trunk peg (trunk top 45 + canopy 22); this is the unit the blind read verifies |

The tree is two pieces on purpose: the canopy prints socket-down, the trunk prints
upright, and both are easier to paint separately. The props live in `parts.glb`;
the `nature_field.glb` field is tiles-only so the patterns are not hidden. `web/tree.glb`
is the assembled trunk + canopy used for the blind read: the trunk/canopy are
components, so judging them alone reports "coat rack" / "cone" rather than "tree".
The trunk's round root and tapered limbs plus the canopy's self-supporting cone are
still verified for printability individually.

## Interfaces

- **Tree:** trunk peg 3.0 x 5.0 mm; canopy socket 3.4 x 5.2 mm. That is
  0.2 mm/side radial clearance, per the project's sliding-fit rule. The canopy
  bottom rests on the trunk top; the peg locates it.
- **Tuft:** blind 2.6 x 1.2 mm socket in the root plug. The tuft is now a glue-in
  prop (or add a 2.4 mm peg to a separate planter); there is no peg on the dirt
  floor tile.
- **Magnets:** all four nature floor tiles keep the standard **OpenForge
  5.0 x 3.0 mm** bores (accepts 5x3, 5x2, 4x3, 4x2 mm and a 5 mm sphere), with
  the 0.5 mm OpenForge base skin. Glue magnets after printing; do not print them
  at nominal size.
- **Borders:** dirt/moss/gravel have a flat 1.5 mm margin; maple has a 2.0 mm
  margin. The patterned relief does not overrun the edge and neighbours butt
  cleanly.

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
.venv\Scripts\python.exe src\verify_nature.py nature_field.glb nature_tiles --shoot

# same-tile 2x2 blocks: the seam/repeat proof
.venv\Scripts\python.exe src\verify_nature.py nature_repeat.glb nature_repeat --shoot

# assembled tree (trunk + canopy): the blind read is on the whole piece
.venv\Scripts\python.exe src\verify_nature.py tree.glb tree_verify --shoot

# one floor tile (use the GLB node name)
.venv\Scripts\python.exe src\verify_nature.py nature_field.glb t_maple `
  --target floor_maple_02 --isolate --material auto --shoot

# assembly gates: no whitelist needed for the tiles-only scenes
.venv\Scripts\python.exe src\assembly_check.py web\nature_field.glb --clearance 0
.venv\Scripts\python.exe src\assembly_check.py web\nature_repeat.glb --clearance 0
.venv\Scripts\python.exe src\assembly_check.py web\parts.glb --clearance 0
.venv\Scripts\python.exe src\assembly_check.py web\tree.glb --clearance 0

# beauty pass (Phase 5)
$env:SHOOT_BEAUTY="1"
.venv\Scripts\python.exe src\shoot.py nature_field.glb beauty
```

Node names matter: the 3x3 field uses `floor_dirt_00`..`_22`; the repeat scene
uses `floor_maple_00` etc. A single floor tile is a square, so its isolated
silhouette score is low by design; judge the macro and the repeat field.

**Blind verifier (required):** `verify_nature.py` writes
`tmp/verify/<tag>/blind/img1..3.png` and `blind_prompt.md`. A fresh sub-agent gets
only those files and "this is a 3D-printable D&D tile"; it must guess the object
and purpose before scoring, then be interrogated. Final rework reads (all after
the geometry changes; colour is never a cue):

| piece | tag | blind guess | result | confidence |
|---|---|---|---|---|
| floor_dirt | `rf_a1` | rough natural-ground (dirt) tile | correct (terrain material open) | medium |
| floor_moss | `rd_a2` | moss/lichen on a stone floor tile | correct (new fused carpet) | medium |
| floor_maple | `rf_a3` | forest-floor leaf-litter tile | correct | ~0.55 |
| floor_gravel | `ri_a4` | rubble/scree/gravel floor tile | correct (biome open) | ~0.70 |
| grass_tuft | `rf_b1` | succulent/agave grass clump (crystal alt.) | correct plant primary | ~0.60 |
| bush | `rw_b2` | bush/shrub on a base (rock/broccoli alt.) | correct | low-medium |
| log | `rl_b3` | fallen hollowed log (pipe/trough alt.) | correct log primary | ~0.60 |
| tree (assembled) | `rf_tree` | conifer tree, trunk + canopy | correct | ~0.70 |

The log took ten blind iterations: the original read barrel/log, then the
flower-vein pass read snake, the subtree pass read boat, the full-round pass read
moulding, and rooting the branches on the visible log surface read **fallen log**
(trough/pipe secondary). The maple read regressed to "flowers" when the veins were
removed, so the veins were restored **per leaf** (clipped to that leaf's footprint,
not to the union of leaves). The tree is only honest when verified assembled: the
canopy alone reads "cone/mushroom" and the trunk alone "coat rack". Do not judge
those components alone.

## Known limits

- The isolated floor-tile silhouette is a square; the verifier's silhouette score
  is not meaningful for a single tile. The repeat scenes are the acceptance.
- Maple: veins are clipped per leaf, but a few vein/stem ends still reach a leaf
  edge; tuck those inside the leaf next. The 2.0 mm border cuts leaf tips at the
  rim. The tile is one body.
- Dirt/gravel: the surface is intentionally soft relief; the smallest stones sit
  near the 0.6 mm feature floor. Gravel has no raised standing pad (the pad read
  as an unexplained plinth). The biome (gravel vs scree vs cave rubble) is still
  ambiguous; the tile read is correct.
- Moss: the fused carpet reads as moss/lichen but has no leaf/frond detail yet;
  the patch rims are the remaining print risk (feathered edges).
- Tuft: the blades are flat and uniform; the crystal alternative is still live.
  Further read work: stronger per-blade taper/curl and marginal teeth.
- Bush: the smoothed lobes read as a bush, but the surface has no leaf vocabulary
  yet and the lower lobes overhang the root mound.
- Log: secondary trough/pipe read remains from the lengthwise top channel and the
  regular end silhouette; branch roots and tip thickness are the next print pass.
- The tree canopy is a stylized conifer, not botanical; the component reads are
  ambiguous by design. The tree is removable; the tuft/bush/log are glue-in props.
