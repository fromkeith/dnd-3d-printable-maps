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
| 1. gather | `refs/*.jpg` + `SOURCES.md` | `sets/nature2/src/gather_refs.py` |
| 2. concept | `concept/*.png` | `generate_image`, reference-guided |
| 3. read the art | `PROPS.md` — candidate parts, silhouettes, scale, base, print orientation | hand-authored |
| 4. build | parametric parts in `sets/nature2/src/nature2.py` | `3d-print-modeling` skill |
| 5. verify | blind read + geometry gates | `docs/AGENT-LOOP.md` |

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

**Colour removed / 3D-texture pass (low-relief texture floors).** The three
built tiles were rendered in a uniform neutral clay material
(`concept/round2_built_clay.png`: paint iso / clay iso / clay macro). Earlier
passes used relief humps, then standing grass tufts and tall daisies; those read
as brittle mini props with no real surface texture. The final trio is low-relief
texture at 200² cells (with tileable noise warping/wearing the base grooves and
adding natural surface undulation) (grass 2.4 mm, earth 2.4 mm, meadow 2.6 mm above base):
noise-warped/worn herringbone stitch/weave grooves on the turf base, noise-warped
quilted clump-cell pillows on leaf patches, noise-warped diamond crosshatch + dimple pits on moss cushions, stipple dots in
soil peeks, flat embossed leaf sprigs (0.26–0.36 mm); on earth noise-warped/worn three-direction
crisscross crackle, dimple stipple, parallel mini-wave ripples in damp hollows,
cut crossing/branching cracks with raised lips and only low faceted stones/clods
(0.28–0.52 mm); on meadow the same turf plus 11 flat embossed daisy medallions
(4–4.8 mm across, 0.75 mm max relief: disc rim, 8 carved petal grooves, ring
groove, centre boss/nub). Blind clay iso reads are in
`tmp/verify/nature2_r2_clay5/blind/verdict.md`: the grooves are legible in
macro, but at arm's length the uniform textured base still reads generic
("sandy seabed", "cracked earth / dry riverbed", "rocky/mossy ground", all
2/5) — paint still provides the specific surface read. A clay-only tabletop
read would need fewer, larger, deeper signature motifs rather than finer
texture.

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
| **built round-2 print geometry** (`floor_grass`, `floor_earth`, `floor_meadow`) | `concept/round2_built_board.png` (canonical renders of the 3 built tiles), `concept/round2_built_angles.png` (iso / macro / top per floor), **`concept/round2_built_clay.png` (colour removed: paint iso / clay iso / clay macro)**; canonical screenshots `sets/nature2/img/floor_grass.png`, `floor_earth.png`, `floor_meadow.png`; blind reads `tmp/verify/nature2_r2_floors/blind/verdict.md` (painted) and `tmp/verify/nature2_r2_clay5/blind/verdict.md` (clay) |
| **built print geometry: round-1 kept floors** (`floor_litter`, `floor_bedrock`) | `concept/built_floors_board.png` (canonical renders: `sets/nature2/img/floor_litter.png`, `floor_bedrock.png`) |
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
