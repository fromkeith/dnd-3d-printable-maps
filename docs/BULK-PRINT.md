# Bulk printing on the Bambu Lab A1 mini

The A1 mini bed is **180 x 180 x 180 mm**.  The set is already built as
print-ready STLs, so bulk printing is a **packing** problem: fill each bed with
as many copies as fit, optionally stack copies in Z with a support gap, and
send the slicer one file per plate.

Tool: **`src/bulk.py`**.  It does not rebuild or modify parts; it loads the
canonical STLs through `src/stlpaths.stlp()` (from `sets/<set>/stl/`), packs
them, and gates the result.

```powershell
# one curated dungeon set: 9 floor surfaces + 9 connector bases -> 2 plates
.venv\Scripts\python.exe src\bulk.py --preset floor-set

# 3 sets at once (54 pieces, 6 plates): open each set's <item>.stl from the table
.venv\Scripts\python.exe src\bulk.py --preset floor-plain-set --sets 3

# walls + their glue-on bases: 34 pieces -> 2 plates
.venv\Scripts\python.exe src\bulk.py --preset wall-set

# anything you want, by count
.venv\Scripts\python.exe src\bulk.py --parts base_floor=18,floor_plain=18,column=8
```

Output lands in **each set's own folder**:

```
sets/<set>/bulk/<run>/
    base_swall_2x1.stl     <- named after the item printed on that plate
    base_swall_2x1.3mf
    manifest.json
    README.md
```

A part belongs to the set that owns its STL (`sets/<set>/stl/`), so a 2×1
wall run writes `sets/generic/bulk/wall-2x1/base_swall_2x1.stl` and
`sets/dwarven/bulk/wall-2x1/wall_straight.stl`.  A mixed plate is named
`<dominant>_mixed.stl`; when one item needs several plates they get `_1`,
`_2`, ....  There is no root `exports/` folder for bulk any more.

| file | use |
|---|---|
| `<item>.stl` | **the file to import into Bambu Studio**; on a stack run it is one connected body per column (posts/rail included) |
| `<item>.3mf` | same plate with one named object per column (per part on a one-layer run) |
| `manifest.json` | every part's position, rotation, height, mass |
| `README.md` | print settings and the file table for that set's plates |
| `web/bulk_<run>_<set>.glb` | plates laid out, for a visual check |

`sets/<set>/stl/` is the source of truth; delete `sets/*/bulk/` at any time and
re-run (`src/build.py` rebuilds the STLs first).

## What fits on one plate

Measured by running the packer on the real STLs with a 3 mm margin, a 3 mm
gap between bases/walls, and **8 mm around two-part floor surfaces** (room for
the support bases under the rim overhang).  Parts normally keep their print
pose (bottom on the bed); the packer only adds a 90 deg yaw in the bed plane.
**Exception:** `base_swall_*` is rotated 90 deg about X onto its long outer
edge face and stacked on top along the 12.7 mm thickness (table rows marked
*bulk pose*).  **Plain template walls (`template_wall_*`) are not bulk-stacked
for now** — they print individually upright from `sets/template/stl/`.
Protruding-face wall surfaces stay one layer (they have no clear stacking
face).  These are **one-layer** counts: with `--stack N`, each cell holds N
copies, so 9 floors become 18, 27 or 36.

| part | footprint (mm) | height | per 180 x 180 plate |
|---|---|---|---|
| `base_floor` | 50.8 x 50.8 | 6.0 | **9** (3 x 3) |
| floor surfaces (`floor_plain`, `floor_rock`, ...) | 50.5 x 50.5 | 5.0-7.0 | **9** |
| `base_floor_half` | 50.8 x 25.4 | 6.0 | **18** |
| `base_floor_small` | 25.4 x 25.4 | 6.0 | **36** |
| `base_swall_1x1` (bulk pose) | 25.4 x 7.0 | 12.7 | 102 |
| `base_swall_2x1` (bulk pose) | 50.8 x 7.0 | 12.7 | **51** |
| `base_swall_3x1` (bulk pose) | 76.2 x 7.0 | 12.7 | **34** |
| `base_swall_4x1` (bulk pose) | 101.6 x 7.0 | 12.7 | **17** |
| `wall_straight` | 50.8 x 12.7 | 30.4 | **33** |
| `wall_mossy` | 50.8 x 15.3 | 29.8 | **27** |
| `wall_pilaster` | 50.8 x 20.7 | 30.4 | **21** |
| `wall_long` | 76.2 x 12.7 | 30.4 | **23** |
| `dais` surface | 50.5 x 50.5 | 19.7 | **9** |
| `base_dais` | 50.8 x 50.8 | 6.0 | **9** |
| platform surfaces (`platform`, `platform_corner_round`) | 50.5 x 50.5 | 19.7 | **9** |
| `base_platform` / `base_platform_corner_round` | 50.8 x 50.8 | 6.0 | **9** |
| `column` | 24 x 24 | 25.0 | **36** |
| `chest` | 20 x 14.1 | 17.0 | 60+ |
| `barrel` | 19 x 19 | 20.0 | **49** |
| `statue` | 33.5 x 24 | 37.5 | **27** |
| `bush` | 21.6 x 21.6 | 17.7 | **49** |
| `tree_canopy` | 26.2 x 26.5 | 22.1 | **25** |

The packer also fills the 27 mm strip that a 3 x 3 grid leaves with 1 x 1
pieces, and mixes surfaces with bases on one plate.  A real mixed set usually
lands at 60-75% true area fill because the pieces are not all one rectangle.

## Stacked columns (`--stack N`)

One flat layer is 9 full tiles.  `--stack N` puts up to N copies in each X/Y
column with a controlled air gap, so a 3 x 3 grid becomes **9 x N pieces**:

```powershell
# 18 floors + 18 bases -> 2 plates (2 high)
.venv\Scripts\python.exe src\bulk.py --parts floor_plain=18,base_floor=18 --stack 2

# 27 mixed floors + 27 bases -> 2 plates (3 high)
.venv\Scripts\python.exe src\bulk.py --preset floor-set --sets 3 --stack 3

# 36 + 36 -> 2 plates (4 high)
.venv\Scripts\python.exe src\bulk.py --parts floor_plain=36,base_floor=36 --stack 4
```

What makes a stack printable: **breakaway ties**.  A slicer cannot print one
object with 27 copies floating in air; it reports "empty layer between..." and
refuses.  The packer therefore joins each column through the air gap with
four 1 mm corner posts at the footprint corners, reaching 0.4 mm into the copy
above and below.  The **wall base (`base_swall_*`) is rotated 90° about X
before packing: it lies on its long outer edge face** — that +Y long face
becomes the top — and stacks on top along the 12.7 mm thickness.  Its four
corner posts therefore sit on that long-face interface, leaving the top face,
locating bosses, sockets and underside clean and vertical.  The base plate
stays at 0.4 mm gap, supports off, 3 mm spacing.  **Plain template walls
(`template_wall_*`) are not bulk-stacked for now**: print them individually
in their normal upright pose from `sets/template/stl/template_wall_*.stl`.
The ties put material through every air gap, so the whole column is one
connected object.  Snip them flush after the print.  This is what makes the
STL/3MF sliceable; it is not an optional decoration.

What is safe to stack:

- **`base_*` parts** are the clean case.  The upper 13.7 mm rim band lands on
  the lower band across a **0.4 mm release gap**; the socket voids are 6 x 6
  holes that bridge.  Print the base plate with **supports OFF** and snap the
  posts; the top of a base is hidden under its surface, so post marks do not
  show.  27-36 bases per plate.  Tree supports are also safe on a base plate
  (verified on a 27-base plate) — they are not required, but they do not hurt
  the hidden top.
- **Floor / dais / platform surfaces** need the slicer to fill the 0.8 mm gap
  with **normal supports**.  `--stack 3` gives 27 surfaces per plate.  The
  **topmost** copy is clean; the **top face of every lower copy gets grid
  scars**, because the support has to stand on the visible face to reach the
  next copy.  Sand/paint those faces, or leave surfaces at one layer per plate.
- **Do not stack wall surfaces.**  A 30.4 mm wall stands on an 0.8 mm, 45 deg
  top cap (R1.2); supports under the next wall have almost no footprint.  Walls
  already pack **33 per layer**, so two plates give 66.

Bases and surfaces are split onto **separate plates automatically**, so a base
plate never gets support material in its magnet sockets.

Slicer settings for a stacked run (validated by slicing with Bambu Studio
0.20 mm Standard on an A1 mini):

- Surface plate: **supports ON**, type **normal(auto)** - **not tree** (tree
  branches spread into the next column), placement **everywhere** (not
  build-plate-only), 2 interface layers, top Z distance 0.2 mm, "critical
  regions only" off.
- Base plate: **supports OFF**.
- **Skirt loops = 0, brim = 0, prime tower = off.**  A skirt or support that
  reaches outside the 3 mm margin is rejected as "G-code outside the printable
  area".  The stack itself is the bed adhesion.
- **Do not auto-arrange.**  The plate is already laid out; auto-arrange sees
  open space around the tall columns and splits the run across extra plates.
  **Auto-orient a surface plate only if it stands the stack on its 7 mm edge**,
  with the decorated face as a vertical outside wall.  That orientation needs
  **no supports** and leaves no top-face scars.  If auto-orient lays the decor
  face on the bed or sideways, reset it; the flat orientation needs normal
  supports.  Auto-orient is also tolerable on a base plate (no visible top).
  Use the `.stl` from the README table for a stacked plate: it is one object,
  so the slicer cannot split or re-arrange the columns.  The `.3mf` is one
  object per column; it slices too, but only if you leave the layout alone.
- Surface plates are spaced at **8 mm**, not 3 mm.  The floor surface's
  2 mm rim overhangs its skirt, so the slicer generates normal supports under
  the bottom tile even at layer 2.  At 3 mm the support bases of two neighbours
  collide and Bambu reports *"G-code paths conflict at layer 2"*
  (`floor_plain_01` <-> `floor_plain_02`).  Eight millimetres clears it; the
  packer applies that automatically to tile-surface plates.
- The gap is already in the model: **0.4 mm** for `base_*`, **0.8 mm** for
  surfaces; `--stack-gap MM` overrides it.  The gate rejects anything under
  0.2 mm, and below ~0.4 mm the copies weld.
- Support material is **extra**: `filament_g` is the parts only.
- A stack does not save plastic or time (same volume + supports); it saves
  **plate swaps**.  One bad interface costs the layers above it, so keep the
  stack to 3-4 unless you have a reason.

### Why not stack the visible floor without supports?

If the top face must stay unscarred, stack **bases only** and keep surfaces at
one layer per plate.  The base stack has no support and no visible marks; the
floor surface is then printed 9 per plate, which is 3 plates for a 27-tile set
instead of 1.  That is the quality/time trade.

### Vertical surface stacks (printed and verified)

Auto-orient can rotate a 3-high surface stack **90°** so it stands on the tile's
7 mm edge.  The 2 mm rim is then a vertical step, not an overhang, and the
decorated face is a vertical outside wall:

- **No supports are needed**, and no support touches the visible texture.
- The layer lines run horizontally across the relief, which reads as stone
  strata.  A 27-surface plate of plain stone floors printed clean this way.
- **Watch the deep relief.**  Plain stone, cracked, large-slab and mosaic floors
  are shallow and fine.  `floor_rock`, `floor_grate` and `floor_carpet` have
  1–3 mm ledges that become horizontal overhangs; inspect those before
  committing a whole plate.
- Bed contact is three 50 mm × 7 mm strips per 3-tile block.  A 3–4 mm brim can
  help, but the verified plate needed none.
- **Capacity:** once the blocks are packed explicitly (a 3-copy block is about
  50.5 × 22.6 mm), a plate holds ~54 surfaces (18 blocks × 3) with 6 mm gaps, or
  ~63 with 3 mm.  Auto-orient leaves the nine 3×3 blocks sparse; a dedicated
  vertical packer is the next step if this finish is acceptable.

### Wall stacks (2×1 brick run)

A 2×1 wall is two parts: `base_swall_2x1` (the 7.0 mm wall base) plus
`wall_straight` (the 30.4 mm brick SURFACE).

```powershell
# 18 wall bases + 18 brick walls -> 2 plates
.venv\Scripts\python.exe src\bulk.py --preset wall-2x1-set --stack 3
```

- **Brick walls (`wall_straight`) stack 3 high** with a 0.4 mm gap and four
  breakaway posts.  The wall's top is a flat **11.1 mm** cap (the 0.8 mm edge is
  a 45 deg shoulder), so the next wall's foot lands on it; the 0.8 mm side lip
  is self-supporting.  **Supports OFF.**  18 walls = 6 columns = one plate;
  33 × 3 = 99 walls would fit a full layer's worth.
- **Wall bases (`base_swall_*`) bulk-print standing on the long edge**:
  rotated 90° about X so the **long outer edge face (+Y) is on top**; copies
  then stack on top along the 12.7 mm thickness.  The 2×1 footprint becomes
  50.8 × 7.0 mm, height 12.7 mm, stack step 13.1 mm (3 high = 38.9 mm).  Four
  1 mm breakaway posts at the footprint corners join the long-face interface
  (clear of the bosses/sockets, which now sit on the vertical side faces).
  Snip and sand the top/bottom faces of the stack (the base's old outer and
  floor edges); the old top face, locating bosses and underside stay clean.
- **Plain template walls (`template_wall_*`) print individually** in their
  normal upright pose from `sets/template/stl/template_wall_2x1.stl`; they are
  not stacked in a bulk plate for now.  The old foot/cap/top faces stay clean.
  Clean styled walls (`wall_straight`, `wall_long`, `wall_tiny`, `wall_niche`,
  `wall_crypt`, `wall_art`) still stack upright with corner posts; the brick
  wall's 0.4 mm gap is the release line.
- Decorated wall surfaces with a face that protrudes past the 12.7 mm foot
  (`wall_arch`, `wall_window`, `wall_pilaster`, `wall_rubble`, `wall_wood`,
  `wall_steel`, `wall_mossy`) stay one layer, because the corner posts would
  land on the decoration.
- Print both plates with supports **OFF**, no skirt/brim.  Snip the four
  posts per stack gap and sand the long-face join; the rotated footprint
  stays inside the 3 mm plate margin.  Template walls print separately.

## Print settings that match the packing

- Printer **A1 mini**, 0.4 mm nozzle, 0.20 mm layer.
- **3 walls, 15% gyroid.**  Tiles are not load-bearing; 3 walls is what lets
  the 1.0 mm magnet socket flex.
- **Supports off** for base/wall/prop plates.  **Floor/dais/platform surface**
  plates need **normal(auto)** supports even at one layer: the surface's 2 mm
  rim overhangs its skirt.  A stacked surface plate is the same, plus posts.
- **Brim off**, and **skirt off** on surface/stacked plates.  The packer uses
  **3 mm** between bases/walls and **8 mm** around tile surfaces so a brim or
  skirt cannot reach the neighbour or leave the build area.  For tall walls use
  glue stick.
- Insert magnets **before** gluing a surface to its base (the surface closes
  the sockets).
- `<item>.stl` imports as one object: use it for a normal by-layer print.
  `<item>.3mf` imports as separate objects: use it if your Bambu Studio
  profile offers **print-by-object** (the slicer enforces the gantry
  clearance) or if you want per-object infill.
- Bambu Studio's multi-plate project format is private metadata inside the
  3MF.  The packer deliberately writes one file per plate instead of guessing
  it: open the first `<item>.stl`, print, clear the bed, open the next.
- Opening a `.3mf` can raise **"The 3mf file has invalid config, load geometry
  data only."**  That is Bambu Studio saying *this generic 3MF has no project
  settings*, not that the plate is broken: click OK and the packed layout and
  separate objects load.  The `.stl` never shows this, which is why it is the
  primary file.  Adding Bambu project settings would bake someone's filament
  profile into the plate, so the packer does not.

## Gate

Every plate is checked before it is written (`bulk.check_plate`):

- every layer sits on its declared **z0** (the first copy on 0; surfaces are
  exported at their assembled height, so the packer drops each copy exactly
  like the slicer does);
- every footprint is inside the bed minus the margin, and the tallest stack
  must fit under the bed height;
- no two bboxes touch or overlap, and two stacked copies sharing X/Y must keep
  at least **0.2 mm of air** between them (below that they fuse);
- the merged plate has exactly the expected **shell count** (R7.13), so a
  hidden fuse or an open part fails the run.

The preview GLB is rendered with `src/shoot.py`; read the PNGs before printing
a new preset.
