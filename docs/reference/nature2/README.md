# nature2 — art-first terrain set

`nature2` is the second temperate-woodland terrain set, built by a different
route than `nature`. The first nature kit started from **text research** (design
notes, material descriptions, then geometry). `nature2` starts from **art**: a
licensed photo moodboard, then generated concept sheets, then a part spec derived
from what the art actually shows. The point is to compare the two methods.

This folder is the set's art package. It is not a shipped asset folder: the
reference photos are third-party (attribution in `SOURCES.md`) and the concept
sheets are direction, not textures.

## The pipeline

| phase | output | tooling |
|---|---|---|
| 0. art direction | biome + style + reference policy | decision, recorded here |
| 1. gather | 
efs/*.jpg + SOURCES.md | sets/nature2/src/gather_refs.py |
| 2. concept | concept/*.png: **iso first + clay plate + macro texture** | HTML5 canvas painters, 
ender_iso.py, generate_image (reference-guided, blocked) |
| 3. read the art | PROPS.md - candidate parts, silhouettes, scale, base, print orientation, texture recipe, budget | **G2 blind reads** (clay + painted) before modelling |
| 4. build | mono-first geometry in sets/nature2/src/nature2.py, clay blind read, then region paint | 3d-print-modeling skill, src/art_flow.py |
| 5. verify | hard gates + clay/painted blind reads + evidence boards | docs/AGENT-LOOP.md, docs/ART-FLOW.md |

The general method distilled from this set's feedback loops (iso concepts, clay
read, low-relief texture floors, noise warping, wall foot hiding, decision-ready
packs) is **docs/ART-FLOW.md**. 
ature2 is the worked example: see
concept/round2_built_clay.png, concept/round3_walls_clay.png and the
	mp/verify/*/blind/verdict.md files.

### 0. Art direction (locked)

- **Biome:** temperate woodland, second pass. Deciduous oak/beech/birch, ferns,
  leaf litter, moss, damp soil, broken stone. Deliberately close to `nature` so
  the two *methods* can be compared, not two different biomes.
- **Style:** stylised hand-painted game art — chunky, simplified forms, strong
  silhouettes, muted warm grey-green palette. Chosen because it translates to
  low-relief printable geometry better than photorealism.
- **Reference policy:** licensed Wikimedia Commons photos (CC0 / PD / CC BY /
  CC BY-SA only) plus generated concept art. No unlicensed images.

### 1. Gather

```powershell
$env:TEMP="C:\code\dnd-map\tmp"; $env:TMP="C:\code\dnd-map\tmp"
.venv\Scripts\python.exe sets\nature2\src\gather_refs.py gather
.venv\Scripts\python.exe sets\nature2\src\gather_refs.py sheet
# read tmp/nature2/contact_sheet.jpg, then promote one per subject:
.venv\Scripts\python.exe sets\nature2\src\gather_refs.py select --pick "oak_bark=1,canopy=1,..."
```

Candidates land in `tmp/nature2/` (scratch, per project rule). Only the curated
picks are copied to `refs/`, and `SOURCES.md` is rewritten from the metadata.
`PINNED` holds exact Commons titles for a subject where search ranking is
unreliable; add a pin rather than re-rolling the search.

The board is 12 subjects, one image each:

| subject | what it anchors |
|---|---|
| `oak_bark` | trunk/bark relief language |
| `canopy` | leaf shape + canopy mass |
| `fern` | undergrowth frond vocabulary |
| `leaf_litter` | floor scatter density + value break-up |
| `mossy_boulder` | rock form + moss edge break-up |
| `fallen_log` | log silhouette + decay detail |
| `forest_path` | path/floor grid language |
| `mushrooms` | scatter prop cluster language |
| `tree_stump` | cut-wood prop + top grain |
| `roots` | root flare / ground transition |
| `ivy` | vine relief on an upright surface |
| `grass_tuft` | tuft blade rhythm |

### 2c. Variant sweep

Each floor and wall composition has **five structural variants**
(`--variant 0..4`), not just a different seed. The extra axes:

- floors: leaf+stone litter, deep drift; scattered boulders, cracked bedrock
  slabs; round-2: grass (tufted lawn, windswept flow, tall tussocks, short
  trampled turf, lush seed heads), dirt (packed, stony, twin ruts, cracked mud,
  leaves/twigs), meadow (white daisies, buttercups, clover + tiny whites, seed
  heads, mixed).
- walls: dry-stacked boulder tiers, boulder outcrop; cross-stacked log pile,
  single massive log; bramble thorns, flowering thicket.

```powershell
.venv\Scripts\python.exe sets\nature2\src\render_shape.py --shape wall_boulder ^
    --variant 3 --seed 58 --out tmp/nature2/variants/wall_boulder_v3.png
```

Contact sheets: `concept/variant_floors.png` and `concept/variant_walls.png`.
Tiling proof: `concept/repeat_floors.png` — each floor tiled 2×2. Roots are
periodic, leaves/rocks are wrapped, and the only line at a seam is the 5-ft grid.
Selected into the canonical board:

| part | variant | why |
|---|---|---|
| `floor_litter` | 1 | densest leaf carpet (kept, built) |
| `floor_moss` | 2 | most varied bedrock, heavy moss (built as `floor_bedrock`) |
| `wall_boulder` | 2 | low outcrop ledge with three rocks on top |
| `wall_log` | 2 | three stacked logs |
| `wall_brush` | 3 | three distinct bushes, densest foliage |

`floor_path` v0 and `floor_roots` v1 were built, then **dropped** after print
review — both went back to the drawing board. Round 2 adds three new floor
candidates, 5 variants each: `floor_grass`, `floor_dirt`, `floor_meadow`
(`concept/round2_floors_variants.png`). Their 2D plates use crisp overlay
silhouettes (tufts, flowers, pebbles/ruts/cracks) over the mottled faceted base
— the same hand-painted read as the litter hero leaves. The three were then
converted to print geometry from the isometric A treatments — `floor_grass`,
`floor_earth` (= concept `floor_dirt` A; the `nature` kit already owns a
`floor_dirt`) and `floor_meadow` — and are registered in the set (five floors
total).

**Colour removed / 3D-texture pass + printer pass (0.4 mm nozzle, 0.20 mm
layers).** Every floor was re-rendered in a uniform neutral clay material
(`concept/round2_built_clay.png`: paint iso / clay iso / clay macro for all
five floors). Earlier passes used relief humps, then standing grass tufts and
tall daisies, then shallow 0.1–0.2 mm grooves; those read as brittle props or
colour-only texture and did not survive slicing on the Bambu A1 mini's 0.4 mm
nozzle (anything < 0.6 mm wide or < 0.2 mm deep is averaged away/filled). The
**printer pass** re-authored all five floors as fused low-relief texture at
240² (0.21 mm cells) using flat-floored, sharp-walled top-hat grooves ≥ 0.8–1.2
mm wide and 0.36–0.6 mm deep (2–3 layers), with noise-warped/worn patterns:
declared heights above base are litter 2.7, bedrock 2.9, grass 2.8, earth 3.5,
meadow 3.4 mm. Turf base = basket-weave/herringbone stitch rows (6.2 mm rows,
3.6 mm stitch pitch, 0.46 mm grooves); leaf patches = 4.4 × 4.0 mm quilted
clump pillows; moss cushions = 4.4 mm diamond crosshatch + flat-bottomed
2.0–2.6 mm dimples; soil peeks = 2.0 mm stipple pits; earth = incised
crisscross crackle (5.2–5.9 mm pitch, 0.50–0.58 mm deep), 2.0 mm dimple
stipple, 3.8 mm-pitch damp mini-wave grooves, 0.72 mm-deep cut cracks, low
faceted stones/clods; meadow = the turf + 9 flat daisy medallions (R 2.45–2.85
mm, 0.62 mm disc, 0.60 mm carved petal grooves, 0.34 mm boss); litter =
0.66–0.68 mm leaves with 0.60 mm midribs, 0.84 mm twigs, 0.34–0.46 mm stones;
bedrock = darker grey `bedrock` slab, 0.34–0.46 mm proud `cliff` pebble chips
/pits, `moss_wall` cushions. Blind reads: painted grass 4/4, earth 3.5/3.5,
meadow 4.5–5/5 (`tmp/verify/nature2_p4_floors_painted/`); clay trio reads as
nature-ground tiles 3–4/5 (`nature2_p4_floors_clay`); litter painted 3/5 and
clay 4/5, bedrock painted 4/5 iso / 4/5 macro / 3/5 top after the darker
`bedrock` slab + `cliff` chips (`nature2_p4_under_*`, re-read
`nature2_p5_bedrock_painted`), clay 3–4/5 (`nature2_p4_under_clay`). The first
printer pass (`p3`, 4–5 mm mesh) was superseded after painted reads dropped to
3/3/4 ("busy"); see `PROPS.md` for the recorded gaps (earth/litter painted
detail softer than grass/meadow, clay species blurry, bedrock "mossy stony
soil" rather than hard bedrock).

**Round-4 water family (`floor_water`, `floor_pond`, `floor_riverbank`).**
Three `base_floor` surfaces share one **water plane 2.3 mm above the base**
and one **periodic wave field** (three integer-cycle wave trains 8.35 / 6.67 /
8.03 mm wavelength, ~1.1-1.4 mm crest-to-trough, amplitude-modulated and
phase-warped, so water edges line up when tiles meet in the same orientation).
Declared heights: water 3.11, pond 3.89, riverbank 3.63 mm.
- Initial concept stage (painted 4-5/5, clay 2-3/5) is in
  `concept/round4_water_board.png`, `round4_water_clay.png`,
  `round4_water_macro.png`, `round4_water_variants.png` (canvas
  `iso_water.html` + `render_iso_water.py`); it captured the first direction
  (central pond, ripple grooves, pads on open water). The human then revised
  the direction - **no lily pads on open water, waves instead of lines/grooves
  on water + riverbank, and `floor_pond` as a corner pond** so the three tiles
  compose dynamic water bodies. Built geometry (v2) implements that revision.
- `floor_water`: tileable sculpted **rolling waves** + smooth concentric ripple
  wavelets around a half-sunk pebble; **no pads/blossom**. Painted by wave
  height (`water` / `water_deep` / `water_light` / `foam`).
- `floor_pond`: **corner pond** - water fills the -X/-Y corner (shore arc
  R ~ 29 mm from the corner, ~57% of the two corner edges), land wraps the
  other 3 quadrants; 0.86 mm crisp bank step, waves, 2 flat octagonal-notched
  lily pads + flat blossom, mud shore arc, 5 faceted stones + chips, 3 flat
  fused reed fans (1.1 mm wide x 0.34 mm high), 8 flat sprigs, 20 moss mounds.
  Rotate 2-4 tiles to assemble a half/full pond or attach a corner to open
  water.
- `floor_riverbank`: land on +Y, tileable water on -Y with the same sculpted
  waves, periodic wavy shoreline in X (period 50.8 mm); 0.84 mm crisp bank
  step, mud strip, 7 stones, 4 reed fans, 3 flat lily pads, 8 sprigs, 20 moss
  mounds. Joins `floor_water` on its water edge and grass/earth on its land
  edge.
- Palette tokens (appended last in `src/materials.py`): `water` #083E58,
  `water_deep` #052F44, `water_light` #135A76, `foam` #2E7C97, `lily` #3E7A2E.
- Final built blind reads (`tmp/verify/nature2_r11_waves_painted` /
  `nature2_r11_waves_clay`): painted water **4 / 4**, pond **4 / 4**,
  riverbank **3.5-4 / 4.5**; clay water **3 / 3**, riverbank **2 / 3**, pond
  **2 / 2**. The waves raised open-water clay from 2/5 (groove version) to
  3/5 ("rolling water / ocean-wave tiles", also dune-like); the corner pond /
  riverbank remain weak in monochrome ("bumpy terrain with clutter / seabed /
  ocean surf") - recorded clay gap; painted tiles are the accepted deliverable.
- Boards: `concept/round4_water_built_board.png`, `round4_water_built_angles.png`,
  `round4_water_built_clay.png`.

A second round-2 pass draws the same three tiles **in isometric** (concept
painter `sets/nature2/src/canvas/iso.html`, renderer
`sets/nature2/src/render_iso.py`) so height, silhouette and cast shadow can be
judged before modelling: `concept/round2_iso_floors.png` (3 tiles × 3 3D
treatments A/B/C) and `concept/round2_iso_hero.png` (draft hero read). The
**isometric view is now the standing rule for future concept art**
(`docs/SHAPE-GUIDE.md` §6).

The iso painter was then reworked from feedback so it tests the real print
translation:
- the top surface is a **faceted heightfield mesh**: every colour blob has its
  own relief — leaf/turf patches are raised bumpy mounds, moss patches slightly
  raised darker cushions, soil peeks recessed hollows; dirt compacted patches
  gently raised, damp patches hollow, and the twin ruts of dirt C are cut into
  the ground as real grooves. Shading per cell from the slope makes the blob
  edges read as 3D.
- grass and meadow tufts are **printable chunky forms**: a low fused mound with
  4–6 thick tapered blunt ribs (tips ~0.62–1.0 mm), not thin hair-like blades.
  Meadow flowers have thick stems (~0.7–0.8 mm) and chunky overlapping petals;
  seed heads are thick stalks with bulky heads; clover leaflets are chunky
  ground decals; stones/clods stay faceted solids with cast shadows.

Read: **dirt A & B** translate cleanly (raised earth patches, hollow damp
patches, faceted stones/clods, hairline cracks; C's ruts are now real grooves);
**meadow** reads strongly (raised leaf-patch relief + thick-stemmed daisy and
buttercup drifts, clover, thick seed heads); **grass** reads as printable low
turf clumps (A), shaggy windswept tufts (B) or big fused tussocks + seed heads
(C) — chunky enough to print, with raised bright-green leaf patches giving the
lawn colour its 3D relief.

### 2. Concept art

Six sheets in `concept/` (prompts in `concept/PROMPTS.md`), generated with the
reference photos attached. **Status: blocked** — the only image models available
bill to an OpenCode API balance that is empty, and the Go subscription has no
image model. Nothing else in phase 1–2 is blocked, so the prompts and reference
set are locked and ready.

### 2b. Canvas route (no hosted generation)

Two HTML5-canvas tools, both interactive and headless via Playwright:

| tool | what it does | verdict |
|---|---|---|
| `src/canvas/voronoi.html` | photo → jittered Voronoi cells, colour sampled per cell | **not concept art**: reads as mosaic or camouflage. Useful only as a material/shape-language study. |
| `src/canvas/facet.html` | code-defined silhouette → distance-field normals → flat Voronoi facets | **works**: invented form with a stylised faceted treatment. 14 compositions — 6 props, 4 floors, 4 walls. |

The lesson: **Voronoi is a shading/texture primitive, not a form generator.** Over
a photograph it destroys the subject; over an authored silhouette it gives the
"chunky hand-painted" look the set wants. The art is the silhouette — that is
where the iteration happens.

Committed canvas boards: `concept/props_board.png` (6 props) and
`concept/tiles_board.png` (4 floors + 4 walls). Floors are top-down material
studies with a flat light and a crisp 5-ft channel; walls are **raw-nature**
barriers (boulder pile, stacked logs, thicket, root-bound bank) with an offset
dark silhouette for depth; props keep the directional key and silhouette outline.
No coursed masonry and no straight flagstone joints: if a mason could build it,
it is the wrong form for this set.

The concept package went through **four blind rounds** with fresh sub-agents on
neutral plates. Round 4 reached 6/6 on floor/wall/prop, with walls at 0.88–0.93.
What the rounds changed and what is still carried into geometry is recorded in
`PROPS.md` → *Blind-read status*; the raw guesses live in
`tmp/nature2/blind/verdict.md`.

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH="C:\code\dnd-map\.cache\ms-playwright"
.venv\Scripts\python.exe sets\nature2\src\render_shape.py --shape tree \
    --out tmp/nature2/concept_samples/tree.png --cell 13 --steps 5
.venv\Scripts\python.exe sets\nature2\src\render_concept.py \
    --img docs/reference/nature2/refs/fallen_log.jpg \
    --out tmp/nature2/concept_samples/voronoi.png --cell 12
```

Open either HTML file directly in a browser for the interactive version (sliders
for cell size, light angle, tone steps, jitter, seed; export PNG).

| sheet | job |
|---|---|
| `keyframe.png` | the set's mood and material relationships in one scene |
| `floor_sheet.png` | four square floor tiles, top-down, with the 5-ft division |
| `wall_sheet.png` | three wall sections, front elevation |
| `tree_sheet.png` | three tree silhouettes + root flare |
| `scatter_sheet.png` | fern, tuft, shrub, mushrooms, stump, log at one scale |
| `palette_board.png` | painted material swatches |

Prompt rules: no text or labels in the image (models render them badly — captions
live in `PROPS.md`); flat, even lighting; neutral background; one consistent
scale per sheet; state "3D-printable tabletop terrain" so the forms stay chunky.

**Concept art is not a texture or a mesh.** It is a form brief. The shipped part
still has to pass the print gates and the blind read. Colour is never a purpose
cue (`docs/SHAPE-GUIDE.md` rule 5).

### 3. Read the art

`PROPS.md` translates each sheet into a candidate part: one-sentence purpose, the
dominant affordance the silhouette must carry, as-modelled size, connector base,
print orientation, and the blind-read risk. A part that cannot state its
affordance in one line does not go into the set.

### 4–5. Build and verify

Once the first part exists, register the set (`SET_ORDER` + `SET_META` +
`MODULE_RULES` in `src/sets.py`), then follow `docs/SETS.md` and the
build → render → blind-read loop in `docs/AGENT-LOOP.md`. A set with no members
fails the build, so registration waits for the first part.

## Where to see the results

| what | path |
|---|---|
| 12-photo reference moodboard | `board.jpg` |
| 6 props, final canvas concept | `concept/props_board.png` |
| 4 floors + 3 walls, final canvas concept | `concept/tiles_board.png` |
| all five variants per floor / wall | `concept/variant_floors.png`, `concept/variant_walls.png` |
| 2×2 tiling proof (seamless floors) | `concept/repeat_floors.png` |
| 3D wall blockouts (boulder, log, brush) | `concept/blockout_board.png` (renders in `.claude/renders/block_*`) |
| **round-2 floor concept art (grass / dirt / meadow)** | `concept/round2_tiles_board.png`, `concept/round2_floors_variants.png` (all 5 variants each), `concept/round2_repeat_floors.png` (2×2 seam proof); sources `tmp/nature2/variants2/` |
| **round-2 isometric 3D-read concept art** | `concept/round2_iso_floors.png` (3×3 variants; relief heightfield + printable chunky tufts), `concept/round2_iso_hero.png`; individual plates `tmp/nature2/iso_concept/iso_floor_*.png`; painter `sets/nature2/src/canvas/iso.html`, renderer `sets/nature2/src/render_iso.py`, sweep `tmp/nature2/iso_sweep.py` |
| **built round-3 wall surfaces** (`wall_boulder`, `wall_log`, `wall_brush`) | `concept/round3_walls_board.png` (canonical 3-up), `concept/round3_walls_angles.png` (iso / macro / front / top per wall), **`concept/round3_walls_clay.png` (colour removed: paint iso / clay iso / clay macro)**; screenshots `sets/nature2/img/wall_{boulder,log,brush}.png`; blind reads `tmp/verify/nature2_walls/blind/verdict.md` (first pass: 4 / 5 / 3), `tmp/verify/nature2_walls2/blind/verdict.md` (refined: 4 / 5 / 4) and `tmp/verify/nature2_walls_clay/blind/verdict.md` (clay: 4 / 5 / 2–3) |
| **built printer-pass floors** (all five: `floor_litter`, `floor_bedrock`, `floor_grass`, `floor_earth`, `floor_meadow`) | `concept/round2_built_board.png` (canonical renders, 5-up), `concept/round2_built_angles.png` (iso / macro / top per floor), **`concept/round2_built_clay.png` (colour removed: paint iso / clay iso / clay macro for all five)**; canonical screenshots `sets/nature2/img/floor_*.png`; blind reads `tmp/verify/nature2_p4_floors_painted/` (2 agents), `nature2_p4_floors_clay/`, `nature2_p4_under_painted/`, `nature2_p4_under_clay/`, `nature2_p5_bedrock_painted/` |
| **built print geometry: round-2 concept trio** (`floor_grass`, `floor_earth`, `floor_meadow`) | earlier boards/blind reads: `tmp/verify/nature2_r2_floors/`, `tmp/verify/nature2_r2_clay5/` |
| **round-4 water-family concepts** | `concept/round4_water_board.png` (colour A), `round4_water_clay.png`, `round4_water_macro.png` (26 mm colour/clay swatches), `round4_water_variants.png` (A/B per tile); painter `canvas/iso_water.html`, renderer `render_iso_water.py`; blind reads `tmp/verify/nature2_r4_concept_painted/`, `nature2_r4_concept_clay/` |
| **built round-4 water family (v2: waves, corner pond)** (`floor_water`, `floor_pond`, `floor_riverbank`) | `concept/round4_water_built_board.png`, `round4_water_built_angles.png`, **`round4_water_built_clay.png`** (paint iso / clay iso / clay macro); screenshots `sets/nature2/img/floor_{water,pond,riverbank}.png`; blind reads `tmp/verify/nature2_r11_waves_painted/` (painted: water 4, pond 4, riverbank 3.5-4.5) and `nature2_r11_waves_clay/` (clay: 3 / 2-3 / 2) plus history `nature2_r5`–`r10` |
| selected 2D variant vs built render, side by side (kept floors) | `concept/concept_vs_built.png` (locked picks: `floor_litter` v1, `floor_moss` v2 from `tmp/nature2/variants/`) |
| built floors, angle sheet (iso / top / rake / macro) | `concept/built_floors_angles.png` (source: `.claude/renders/small/built_floor_*`) |
| **untextured STL clay sheet** (modelled 5-ft joint + relief proof) | `concept/built_floors_clay.png` (source: `.claude/renders/small/clay_floor_*`) |
| selected 2D variant vs built render, side by side (kept floors) | `concept/concept_vs_built.png` (locked picks: `floor_litter` v1, `floor_moss` v2 from `tmp/nature2/variants/`) |
| part spec, sizes, gates, blind-read status | `PROPS.md` |
| set brief and status | `../sets/nature2/BRIEF.md` |
| full blind-read log (7 concept rounds + 3D) | `tmp/nature2/blind/verdict.md`, `tmp/nature2/blockout/` |
| interactive concept painter | open `sets/nature2/src/canvas/facet.html` in a browser |
| blockout GLBs + script | `tmp/nature2/blockout/*.glb`, `sets/nature2/src/wall_blockout.py` |

## Folder map

| path | contents |
|---|---|
| `refs/` | 12 curated Commons thumbnails (attribution in `SOURCES.md`) |
| `board.jpg` | labelled moodboard of the 12 refs (`make_board.py`) |
| `palette.json` | colour clusters measured from the photos |
| `concept/` | generated sheets + `PROMPTS.md` + `props_board.png`, `tiles_board.png` |
| `../../sets/nature2/src/canvas/` | the HTML5-canvas tools (`voronoi.html`, `facet.html`, `iso.html` isometric concept painter) |
| `SOURCES.md` | licence + author + source for every reference |
| `PROPS.md` | art → part spec (floors, walls, props) |
| `../../sets/nature2/src/gather_refs.py` | the gatherer (reusable for other sets) |
| `../../sets/nature2/BRIEF.md` | the set's one-page brief |

## Why art first

The `nature` kit's weakest reads came from form decisions made in prose: the log
went through ten blind iterations, the tuft still reads "crystal" as an
alternative, the bush has no leaf vocabulary. A concept sheet forces the *shape*
question before the mesh exists — silhouette, proportion and affordance are
argued in pixels, cheaply, instead of in boolean operations after the fact.
