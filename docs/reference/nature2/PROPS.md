# nature2 — art → part spec

Phase 3. This is the bridge from the concept boards to geometry. Every row comes
from something visible in `concept/props_board.png` or
`concept/tiles_board.png`; every claim is a **target**, not a built dimension.
No part is registered until it exists in `sets/nature2/src/nature2.py` and passes
`src/checks.py`.

## How to read this

- **Purpose** — one sentence. If it needs two, the form is confused.
- **Affordance** — the one thing the silhouette must carry.
- **Target size** — the concept's proportion translated to mm, before print
  gates. Floors are 50.5 × 50.5 surfaces; walls ride the 12.7 mm wall envelope.
- **Base** — connector it rides (`docs/OPENFORGE-SPEC.md`). Props carry none.
- **Print** — orientation and the failure mode to watch.
- **Read risk** — what a blind verifier is likely to call it if the form is weak.

## Floors — surfaces on `base_floor`

| part | purpose | affordance | target size | base | print | read risk |
|---|---|---|---|---|---|---|
| `floor_litter` (= concept `floor_litter` v1) | walkable forest floor under deciduous trees | brown and green pointed leaf blades with a raised midrib, crisp faceted tan/green ground patches, twigs, small filler leaves | 50.5², 2.4 above base | `base_floor` | face up | "seeds" if leaves lose their pointed blade + midrib and become blobs |
| `floor_bedrock` (= concept `floor_moss` v2) | damp grey bedrock slab in deep shade | flat light-grey slab, dotted dark pebble-chip arcs along lump outlines, bright moss cushions — **no hummocks, no straight joints** | 50.5², 2.4 above base | `base_floor` | face up | reads as flagstones/bricks if straight joints appear or the moss spread turns into a green wash |
| `floor_water` (round-4 water family) | open water / lake cell | tileable sculpted rolling 3D waves (3 warped wave trains 6.7–8.4 mm wavelength, ~1.1–1.4 mm crest-to-trough) + smooth concentric ripple wavelets around a half-sunk pebble; **no lily pads** | 50.5², water plane 2.3 above base (3.11 declared) | `base_floor` | face up | reads as ripples/dunes if the wave crests are too soft or pale |
| `floor_pond` (round-4 water family) | **corner pond** tile (water in one corner; rotate 2–4 tiles to build dynamic ponds) | water fills the −X/−Y corner (shore arc R 29 mm ≈ 57% of two edges) with sculpted waves, 2 flat lily pads + blossom; land wraps the other 3 quadrants; crisp 0.86 mm bank step, mud shore arc, 5 stones + chips, 3 flat reed fans, 8 sprigs, 20 moss mounds | 50.5², water plane 2.3 above base (3.89 declared) | `base_floor` | face up | bank reads as rubble/parquet or the corner basin as a pit if the step/pads are faint |
| `floor_riverbank` (round-4 water family) | land/water edge between grass/earth and open water | land on +Y, tileable open water on −Y with the same sculpted waves, periodic wavy shoreline in X with a crisp 0.84 mm bank step; mud strip, 7 shore stones, 4 reed fans, 3 lily pads, 8 sprigs, 20 mounds | 50.5², water plane 2.3 above base (3.63 declared) | `base_floor` | face up | reads as two unrelated floor types if the shore step/reeds do not join |
The first-round `floor_path` and `floor_roots` were **dropped** after print
review and went back to the drawing board. Their replacements are three round-2
candidates, now converted to print geometry and registered (`floor_grass`,
`floor_earth`, `floor_meadow`; see *Built print parts* below). `floor_earth` is
the built name for concept `floor_dirt` (the removed first `nature` kit owned
a `floor_dirt`, so this set uses `floor_earth`).

| round-2 candidate (built name) | purpose | affordance | variants (5 each) | built pick |
|---|---|---|---|---|
| `floor_grass` | turf / walkable lawn | clumps of bold pointed grass blades on a mottled moss/leaf lawn, occasional soil peek | v0 tufted lawn, v1 windswept flow, v2 tall tussocks with gaps, v3 short trampled turf + soil flecks, v4 lush grass with pale/golden seed heads | grass A: low-relief textured turf + flat leaf sprigs |
| `floor_dirt` (`floor_earth`) | packed bare earth / trodden clearing | open bare soil with compacted pale earth patches, pebbles and grit — no vegetation cover | v0 trodden hard-packed earth, v1 stony dirt, v2 twin wavy ruts crossing the tile, v3 dry cracked mud, v4 bare earth with a few fallen leaves/twigs | dirt A: textured cracked earth, low stones/clods |
| `floor_meadow` | wildflower-rich grassland | grass turf broken up by flower drifts / seed stems so it reads distinct from plain grass | v0 white daisy drifts, v1 golden buttercups, v2 clover + tiny white flowers, v3 tall seed-head meadow, v4 mixed daisies + buttercups | meadow A: flat embossed daisy medallions on textured turf |

**Isometric read (round-2 art — standing rule for future concept art).** The
three candidates are painted in isometric (`concept/round2_iso_floors.png`,
3 treatments A/B/C per tile; `concept/round2_iso_hero.png`, draft hero read;
painter `canvas/iso.html`; see `docs/SHAPE-GUIDE.md` §6). The painter models the
top as a **faceted heightfield** so every colour blob carries relief, and draws
only **printable forms**:
- colour blobs become real height: leaf/turf patches raised ~0.95 mm bumpy
  mounds, moss patches raised ~0.36 mm darker cushions, soil peeks recessed
  ~0.78 mm; dirt compacted patches raised ~0.32 mm, damp patches hollow ~0.27 mm,
  dirt C's twin ruts cut ~0.62 mm into the ground with raised lips.
- grass/meadow tufts are chunky fused turf mounds with 4–6 thick tapered blunt
  ribs (tips 0.62–1.0 mm), never hair-thin blades; meadow stems ≈ 0.7 mm thick
  with chunky overlapping petals, thick seed-head stalks, chunky clover
  leaflets; stones/clods remain faceted solids with cast shadows.
Verdict: **dirt A & B** translate cleanly (raised/hollow earth, stones, clods,
hairline cracks; C ruts now read as real carved grooves); **meadow** reads
strongly (raised leaf relief + thick-stemmed daisy / buttercup drifts, clover,
thick seed heads); **grass** reads as printable low turf clumps (A), shaggy
windswept tufts (B) or big fused tussocks + seed heads (C). Previous round's
thin individual blades were dropped as unprintable.

Built floors carry the 5-ft division as a channel in the material (R7.15): a
cross at the 25.4 mm lines plus the perimeter border. The concept draws it as a
crisp joint; the printable version is a modelled cut/compaction, not paint.

## Walls — surfaces on `base_swall_<n>x1`

| part | purpose | affordance | target size | base | print | read risk |
|---|---|---|---|---|---|---|
| `wall2_boulder` | a low rock outcrop | one continuous ledge with a few large boulders on top — a single rock mass, not a scatter | 50.5 long × 12.7 high × ~6 deep | `base_swall_2x1` | relief up | "rock pile" if the ledge breaks into separate stones |
| `wall2_log` | a fallen-log barrier | two stacked full-round logs, branch stubs, moss on top | 50.5 × 12.7 | `base_swall_2x1` | relief up | two separate sausages if the logs do not touch |
| `wall2_brush` | a few large bushes as a barrier | two to four irregular bush masses with visible woody stems and gaps between them | 50.5 × 12.7 | `base_swall_2x1` | relief up | "hedge" if the bushes merge into one continuous row |

`wall2_root` was **cut**: the root-tangle concept read as wire loops rather than
roots. The set ships three natural barriers — boulder, log and thicket — rather
than a weak fourth.

**Built wall surfaces (round 3).** All three are now registered print geometry
in `sets/nature2/src/nature2.py` (same names without the `2`:
`wall_boulder`, `wall_log`, `wall_brush`), exported to `sets/nature2/stl/` and
`web/nature2.glb`. Each is a two-part **surface** on `base_swall_2x1`: foot at
z=6.0 spanning 50.8 × 12.7 mm with the two blind locating pockets, overall X
50.8 mm, top at 36.4 mm (`TILE_TOTAL + WALL_H`, R7.12), one watertight body
(R7.13), seat/drop/pocket-locate gates pass. Geometry is authored in the
carved-deco frame, normalised to the wall top, clipped to ±25.4 mm in X,
trimmed to a low hidden foot core/plinth, mounted through
`geo.as_wall_surface`, then region-painted.

| part | form built | extents (mm) | notes |
|---|---|---|---|
| `wall_boulder` | 12 jittered icosphere boulders (peak crag left of centre at 36.4 mm) + 13 mid rubble rocks + 24 bank mounds + 14 edge clods + 6 end clods + 5 moss pads | 50.8 × 19.9 × 30.4 above foot | dark granite `cliff` token, muted `moss_wall` on upper faces/pads, `earth` bank masks cover the plinth |
| `wall_log` | 3 stacked bark-fluted logs (24 rings along length, radius 4.6/4.2/3.8) with protruding sawn end-ring discs, 4 knots, 10 bank lumps + 6 side stones, double-coil rope torus bands at x=−9/+9 (radius 0.48 per coil), 3 varied front stakes with blunt chisel tips (r 0.88–1.62), 2 knotted branch stubs, 3 moss pads | 50.8 × 13.4 × 30.4 above foot | `wood`, `pale` end grain, `moss_wall` top/pads, `clay` stakes, `vein` rope bands, `earth` bank |
| `wall_brush` | 5 overlapping bush masses (15 crown/mid/skirt lobe sets of jittered icospheres), 8 leaf sprays per mass, short interior stems + 4 gnarled multi-segment forked gap stems, 10 bank mounds + 16 edge clods + 4 end lumps + 9 low foliage/leaf skirt lobes | 50.8 × 16.6 × 30.4 above foot | `bush_dark` body, `bush` lit patches, `moss_wall` highlights, `wood` stems, `earth` bank |

Iteration: first wall pass (standing on the house wall contract) read as pale
rocks on a plank, a log pile with hidden stakes/striped lime moss, and evenly
spaced lollipop trees. Fixed by darkening the wall palette (cliff/moss/bush
tokens), covering the plinth with bank clods, moving stakes to the front with
varied lean/size, double-coil rope wraps, correcting the bark-log scale so sawn
ends show, rebuilding the thicket with crown+mid+skirt lobes and forked gap
stems. Boards: `concept/round3_walls_board.png` and
`concept/round3_walls_angles.png` (generator `tmp/nature2/built_walls_board.py`);
blind reads `tmp/verify/nature2_walls*/blind/verdict.md` - first pass: boulder
4/5, log 5/5, brush 3/5; refined pass: boulder 4/5, log 5/5, brush 4/5 (grove /
overgrown hedge), recorded in `walls2/blind/verdict.md`.
**Colour removed (neutral clay):** `concept/round3_walls_clay.png` (paint iso /
clay iso / clay macro; generator `tmp/nature2/built_walls_clay_board.py`);
blind read `tmp/verify/nature2_walls_clay/blind/verdict.md`: boulder **4/5**
(rocky outcrop / rubble wall), log **5/5** (log palisade), brush **2-3/5**
(organic overgrown wall, but clay lobes ambiguous between thicket, mossy
boulders and fungus; colour still carries the foliage read).

Walls are **surfaces**, not one-piece walls: the locating bosses and flex sockets
stay in the base. A corner is two straight walls meeting at 90° (`geo.corner_arms`);
nothing extra prints.

## Props

| part | purpose | affordance | target size | print | read risk |
|---|---|---|---|---|---|
| `tree2_trunk` | the trunk of a broadleaf tree | tapered fissured trunk on a wide root flare, canopy peg on top | ~16 × 15 × 45 | root flare down | "post" if the taper is weak |
| `tree2_canopy` | the crown of the same tree | wide irregular lobed mass, one sky gap at the edge, not a cone | ~27 × 26 × 22 | socket down | "broccoli" if lobes are uniform |
| `bush2` | low shrub | an irregular lobed mass with leaf-tip bumps, no trunk | ~20 × 19 × 14 | root mound down | "rock" if the top is smooth |
| `log2` | fallen trunk | full-round log, rounded ends, 3 tapered branch stubs, moss on top | ~40 × 15 × 13 | chord bed down | "loaf" if the ends are square |
| `boulder2` | mossy boulder | flat base, faceted mass, moss on the upper face only | ~24 × 20 × 15 | base down | "rock" is enough |
| `mushroom2` | fungus cluster | three caps at different heights, one dominant | ~18 × 14 × 14 | base down | "umbrella" if the caps are flat discs |
| `fern2` | fern clump | arching rachis with staggered tapered pinnae | ~22 × 16 × 16 | root down | "Christmas tree" if pinnae are even |

`tree2` is verified **assembled** (trunk + canopy), same rule as the removed
first `nature` kit's tree
(`docs/NATURE-KIT.md`): the components alone do not read as a tree.

## What the art decided

- **Raw nature, not masonry.** No coursed blocks and no straight flagstone
  joints. Barriers are boulder piles, fallen logs, thickets and root-bound
  banks; floors are leaf litter, mossy bedrock, relief-turf grass, packed earth
  (the dropped path/roots were replaced by round-2 ground covers) and daisy
  meadow. If a form could be built by a mason, it is the wrong form for this set.
- **Scale hierarchy.** A floor tile must read as ground at 28 mm; a log or
  boulder is a landmark; a fern/mushroom is dressing. The board keeps one
  consistent scale per sheet so these relationships stay honest.
- **Palette.** Sampled from the photo board, not invented:
  wood `#6D5338`, leaf `#5A9738`, moss `#708631`, soil `#473E32`,
  fungus `#CCD2BE`. Stone is still unsampled (the photos have no clean stone);
  the wall board is the placeholder, and `palette.json` says so.
- **Light.** Props use a directional key (upper-left); floors are top-down and
  flat, walls are top-lit. That is a *concept* convention; the printed part has
  no lighting, so the relief has to carry it.
- **Detail level.** Bark lines, grain, cracks and cap spots are one vector pass,
  not texture. If a detail cannot survive a 0.4 mm nozzle, it does not belong in
  `PROPS.md` — it belongs in paint.

## What we did not copy from the references

- Photographic surface noise. The photos set **scale, proportion and material
  relationships**, not pixel detail.
- Colour as a purpose cue. Every form must survive a grey render
  (`docs/SHAPE-GUIDE.md` rule 5).
- The photo mosaic look. The first Voronoi test produced camouflage; that is a
  texture generator, not a form. See `README.md` §2b.

## Gates each part inherits

- **R7.15** — the as-built floor shows the 5-ft division.
- **R7.13** — one connected body; moss/roots/leaves embed ≥0.1–0.3 mm.
- **R2.9** — any sliding/insert fit (tree peg, wall surfaces) keeps ≥0.1 mm/side
  on the full decorated envelope.
- **R7.12** — footprint/height measured from the mesh, not the params.
- **R7.3** — any new interface gets its gate the same turn.

## Built print parts (phase 4)

**Five floors are built and registered**: `floor_litter` and `floor_bedrock`
(round 1, kept), plus the three round-2 conversions `floor_grass`,
`floor_earth` (concept `floor_dirt` A) and `floor_meadow`
(`sets/nature2/src/nature2.py`, loaded through `src/nature2.py`), exported to
`sets/nature2/stl/` and catalogued in `web/nature2.glb`. `floor_path` and
`floor_roots` were **dropped** after print review (their code, registry entries,
STLs and screenshots were removed).

| part | source treatment | declared height above base | relief built |
|---|---|---|---|
| `floor_litter` | `floor_litter` v1 | 2.7 mm | 20 hero lobed leaves (10 brown, 10 green; **0.66–0.68 mm thick** with a **0.60 mm raised midrib** groove/ridge, slight random curl, min-spaced) + 24 curled filler leaves varied in size/colour (wood/leaf/moss), 6 twigs (**0.84 mm wide × 0.42–0.46 mm proud**), 8 pale faceted stones (**0.34–0.46 mm relief**), multi-lobed tan + green ground patches (**0.42 mm pads**, 2–3 lobe clover blobs) |
| `floor_bedrock` | `floor_moss` v2 | 2.9 mm | softly cloudy grey slab (`bedrock` token; extra fine grain); ~90 **chunky** dark pebble marks (`cliff` token) along 22 lump outlines — about half proud chips (**0.52–0.82 × 0.32–0.45 mm**, 0.34–0.46 mm relief, taper 0.72), half deeper pebble-shaped pits cut into the slab (**0.34–0.46 mm deep**, 1.14× wider); 15 ragged multi-lobed moss cushion clusters (~30 cushions, `moss_wall`, **0.48–0.84 mm**). Broad raised stone "plates" were tried and dropped; no hummocks/crevices |
| `floor_grass` | iso concept grass A | 2.8 mm | **printer-pass woven turf** at 240² (0.21 mm cells): base turf carved with flat-floored **basket-weave / herringbone stitch** (rows **6.2 mm** apart, 1.0 mm seam grooves; **3.6 mm** stitch pitch flipping each row, 0.9 mm wide, **0.46 mm deep**), **phase-warped and patchily worn** by tileable noise (24 / 40 / 72 cycles); leaf patches (+0.55 mm, abruptly shouldered) carry staggered **4.4 × 4.0 mm quilted clump pillows** (flat tops, 0.52 mm relief); moss cushions (+0.40 mm) carry a **4.4 mm diamond crosshatch** (0.96 mm wide, 0.42 mm deep) + flat-bottomed **2.0–2.6 mm dimples** (0.44 mm); soil peeks (−0.42 mm) carry **2.0 mm flat-bottomed stipple pits** (0.42 mm deep, 4.0 × 3.8 mm pitch); natural undulation ±~0.07 mm; 8 clusters of **flat embossed leaf sprigs** (3–5 blades, 2.05–2.55 mm long × 0.98–1.18 wide × 0.52–0.70 high, fused flat — not standing). No standing tufts |
| `floor_earth` | iso concept dirt A | 3.5 mm | **printer-pass cracked earth** at 240²: three-direction **incised flat-floored crisscross crackle** (0.96–1.04 mm wide, **0.50–0.58 mm deep**, 5.2–5.9 mm pitch) warped/worn by noise (24 / 42 / 76 cycles), **2.0 mm flat-bottomed dimple stipple** on base earth (0.40 mm deep, 4.2 × 4.0 mm pitch), **3.8 mm-pitch parallel mini-wave grooves** in damp hollows (1.24 mm wide, 0.44 mm deep, warped crests), 3 long crossing + 5 short cut crack networks (**0.76 mm flat floor, 0.72 mm deep**, raised lip +0.16), raised packed patches (+0.54 mm) with crust rim, 8 faceted stones (relief 0.55–0.85 mm), 6 grit pebbles (0.28–0.42 mm), 6 low lobed clods (r 1.25–1.85 mm, relief 0.42–0.58 mm) — no tall props |
| `floor_meadow` | iso concept meadow A | 3.4 mm | same **printer-pass woven turf** as grass + **9 placed flat daisy medallions** (spec 10, R **2.45–2.85 mm**, baked into the heightfield): raised disc **+0.62 mm**, 8 carved petal grooves **0.60 mm deep / >0.7 mm wide**, raised centre **boss +0.34 mm**; 8 clusters of flat leaf sprigs; pale petal discs + gold centres painted over the relief |

**Colour removed — 3D texture replacing the colour cues.** Every floor was
re-rendered in a single neutral clay material (`_clay_nature2.glb` made from
`web/nature2.glb`, shot with `shoot.py`; board
`concept/round2_built_clay.png`). The first conversion passes used sculpted
humps and then standing grass tufts / tall daisies (brittle mini props). The
**printer pass** then re-authored every floor for the Bambu A1 mini's 0.4 mm
nozzle / 0.20 mm layers (the cause of the "missing detail" complaint): anything
< 0.2 mm deep or < 0.6 mm wide is averaged away by the slicer. Floors are now
flat, fused low-relief **texture** floors at 240² (0.21 mm cells) with
flat-floored, sharp-walled grooves **≥ 0.8 mm wide and ≥ 0.36–0.6 mm deep**
(2–3 layers), and chunky fused leaf/twig/stone/moss forms that survive
slicing. No standing stems, blades or legs.

| colour zone | colour it carried | 3D texture now (printer pass) |
|---|---|---|
| base turf (olive) | lawn between patches | basket-weave / herringbone stitch rows 6.2 mm apart, stitch pitch 3.6 mm flipping each row, 0.46 mm deep flat grooves |
| leaf / turf patch (bright green) | fresh growth patch | raised crisp-edged patch + staggered 4.4 × 4.0 mm quilted clump pillows, 0.52 mm relief |
| moss cushion (lighter olive) | moss vs turf | raised pillow + 4.4 mm diamond crosshatch (0.42 mm grooves) + flat-bottomed 2.0–2.6 mm dimples (0.44 mm) |
| soil peek (dark brown) | bare exposed soil | shallow hollow + staggered 2.0 mm flat-bottomed stipple pits (0.42 mm) |
| grass / meadow motif | blades / flowers | flat fused leaf sprigs (0.52–0.70 mm high, 0.98–1.18 wide) and flat daisy medallions (R 2.45–2.85 mm, 0.62 mm disc, 0.60 mm carved petal grooves, 0.34 mm boss) — no stems or standing props |
| packed clay patch (tan) | compacted dry earth | raised crisp patch + crust rim + incised crisscross crackle (0.96–1.04 mm wide, 0.50–0.58 mm deep, 5.2–5.9 mm pitch) |
| damp hollow (dark) | damp/dark earth | shallow bowl + 3.8 mm pitch parallel mini-wave grooves (1.24 mm wide, 0.44 mm deep) |
| earth base | loose soil | crisscross crackle net + 2.0 mm flat-bottomed dimple stipple (0.40 mm) + cut cracks (0.76 mm floor, 0.72 mm deep) + stones/clods |
| petal / centre (white / gold) | daisy parts | medallion disc (0.62 mm) with 8 carved petal grooves (0.60 mm) + raised centre boss (0.34 mm) |
| leaf litter | fallen leaves/twigs | 0.66–0.68 mm thick lobed leaves with 0.60 mm raised midribs, 0.42 mm patch pads, 0.84 mm twigs, 0.34–0.46 mm stones |
| bedrock | slab + pebble marks + moss | `bedrock` grey slab, 0.34–0.46 mm proud `cliff` pebble chips / 0.34–0.46 mm deep cut pits, 0.48–0.84 mm `moss_wall` cushions |

Blind reads of the printer-pass geometry: painted
`tmp/verify/nature2_p4_floors_painted/blind/blind_verdict.md` (two independent
agents; bedrock re-read `nature2_p5_bedrock_painted`), clay
`tmp/verify/nature2_p4_floors_clay/blind/blind_verdict.md`,
`tmp/verify/nature2_p4_under_painted/blind/blind_verdict.md` and
`tmp/verify/nature2_p4_under_clay/blind/blind_verdict.md`. Earlier clay reads
are kept in `tmp/verify/nature2_r2_clay*/blind/` (the herringbone/crackle
version was called "water" / "rippled sand" / "rocky ground" 2/5 because its
grooves were shallow; the printer pass deepened and sharpened them into real
top-hat relief, and the first printer pass `p3` was enlarged and calmed because
two agents called the dense 4–5 mm patterns busy).

**Printer-pass blind reads (recorded).** Painted, two independent agents on
the trio (`p4_floors_painted`): grass **4 / 4** ("mossy / grassy forest floor"),
meadow **5 / 4.5** ("flowering meadow with daisies"), earth **3.5 / 3.5**
("natural brown dirt/earth ground" — recognised, generic; pale grit pebbles
read slightly out of place). Litter painted **3/5** ("earthy ground with moss
and stones" — the saturated `leaf` green reads slightly lime and the ochre
lumps stay ambiguous at arm's length). Bedrock painted first read **2–3/5**
("pale snow / frost / ash" — failed), re-read after the darker `bedrock` slab
and dark `cliff` chips (`p5_bedrock_painted`): **4/5 iso, 4/5 macro, 3/5 top**
("mossy rocky / stony ground" — passes, still "mossy stony soil" rather than
specifically hard bedrock; pebble arcs read slightly like trails). Clay
(`p4_floors_clay`): grass 3 ("forest-floor twig litter"), earth 4 ("bramble /
branch floor"), meadow 3.5 ("flowering ground cover") — family pass; clay
(`p4_under_clay`): litter 4 ("rocky rubble"), bedrock 3 iso / 4 macro
("pebbly / boulder-strewn ground") — family pass. Remaining recorded gaps:
litter/earth painted detail is softer than grass/meadow, and clay never names
grass vs litter exactly — colour plus the larger 5–6 mm flat grooves carry the
species distinction.

**Round-4 water family (human-directed v2: sculpted waves, corner pond).**
Three new floor surfaces on `base_floor` (same two-part contract, 50.5 rim,
modelled grid channel R7.15, one watertight body R7.13). All three share the
**same water plane 2.3 mm above the base** and the **same periodic wave field**
(`_WATER_WAVE_SEED`, three integer-cycle wave trains 8.35 / 6.67 / 8.03 mm
wavelength, amplitude-modulated and phase-warped) so water edges line up in
height when `floor_water`, `floor_riverbank` and `floor_pond` are placed in
the same orientation. Waves are sculpted 3D swells (~1.1-1.4 mm
crest-to-trough, 5-7 layers) - not grooves/lines.

- **`floor_water`** (declared 3.11 mm; plate 1.5 mm): tileable open water at
  240²; rolling waves + **smooth concentric ripple wavelets** (0.30 mm, 3.3 mm
  spacing) around a half-sunk pebble; **no lily pads or blossom** (removed per
  direction so the tile simply reads as water and tiles on every edge).
  Painted `water` (#083E58), `water_deep` (#052F44), `water_light` (#135A76),
  `foam` (#2E7C97) by wave height (trough < -0.07, crest > 0.24, foam tips
  > 0.52); `lily` (#3E7A2E) only on pond/riverbank pads.
- **`floor_pond`** (declared 3.89 mm): **corner pond** - water fills the
  -X/-Y corner (normalised radius from the tile corner, shore arc R ~ 29 mm,
  ~57% of the two corner edges), land wraps the other three quadrants. Rotate
  2-4 tiles to form a half/full pond of any size or attach a water corner to
  `floor_water`/`floor_riverbank`. Water recessed 0.86 mm with a crisp bank
  step (r 0.995 -> 1.08); shared waves + smooth ripples around a pebble; 2 flat
  fused **lily pads** (R 3.3 / 2.5 mm, 0.55 mm + 0.08 boss, V notch) + one
  flat lily blossom; mud shore arc (r 1.0-1.23, `clay`/`earth`/`soil`); 5
  faceted shore stones + ~5 chips; 3 flat fused reed fans (4-5 blades, 1.1 mm
  wide x 0.34 mm high, 5.0-5.8 mm long); 8 flat leaf sprigs; 20 organic moss
  mounds (0.34 mm, no grid/chevron/stipple).
- **`floor_riverbank`** (declared 3.63 mm): land on +Y, tileable water on -Y
  with the **same sculpted waves** as `floor_water`, periodic wavy shore in X
  (`y0 -1, a1 3, a2 1 mm`) so banks repeat in X and butt `floor_water` on the
  water edge / grass-earth on the land edge; crisp 0.84 mm bank step; mud
  strip d 0-1.9; shared waves + ripple wavelets around a pebble; 3 flat lily
  pads (R 3.2/2.6/2.2 mm); 7 faceted shore stones + chips; 4 reed fans (2 at
  the waterline, 2 grass clumps); 8 leaf sprigs; 20 moss mounds.

**Round-4 concept plates + human revision.** Initial concepts were drawn in
`canvas/iso_water.html` + `render_iso_water.py` (`concept/round4_water_board.png`,
`round4_water_clay.png`, `round4_water_macro.png`, `round4_water_variants.png`)
and blind-read (painted 4-5/5, clay 2-3/5). Direction was then revised by the
human: open water **without lily pads**, **waves instead of groove lines** on
water + riverbank, and `floor_pond` moved from a central pond to a **corner
pond** for composable water bodies. The built geometry (v2) implements that
direction; the concept plates document the earlier direction, and the built
boards below are the evidence for the shipped tiles.

**Round-4 built evidence (final v2, G3-G5).** Boards:
`concept/round4_water_built_board.png` (canonical 3-up),
`round4_water_built_angles.png` (iso/macro/top), `round4_water_built_clay.png`
(paint iso / clay iso / clay macro). Blind reads (fresh agents, neutral images):
- painted final (`tmp/verify/nature2_r11_waves_painted`): open water **4 / 4**
  ("water / ocean-wave surface tiles"), pond **4 / 4** ("pond / stream-bank
  tiles"), riverbank **3.5-4 / 4.5** ("pond-edge / waterside tiles"). Recorded
  nits: pale crests can drift toward foam/snow in one glance, the tiny pebble
  inside the ripple rings is subtle, mauve earth patches read slightly purple,
  riverbank pads are saturated/curled.
- clay final (`tmp/verify/nature2_r11_waves_clay`): open water **3 / 3**
  ("rolling water / ocean-wave floor tiles", also could be sand dunes),
  riverbank **2 / 3** ("ocean surf / marsh-crossing"), pond **2 / 2** ("bumpy
  terrain with clutter / seabed"). **Clay gap recorded:** waves lifted open
  water clay from 2/5 (groove version) to 3/5, but in monochrome the family
  only reads as rolling-relief natural ground/water tiles - corner pond
  details do not name a pond without colour; a further clay-only push would
  need exaggerated crests/rim or a sculpted pad cluster (human trade-off call).
- Iteration history: `tmp/verify/nature2_r4_concept_*`, `nature2_r4_built_*`,
  `nature2_r5_*` ... `nature2_r10_final_painted`, `nature2_r11_waves_*`.

**Print-friendly relief (R1 / tabletop use).** Declared heights above base are
**2.7 mm** (litter), **2.9 mm** (bedrock), **2.8 mm** (grass), **3.5 mm**
(earth) and **3.4 mm** (meadow). Everything is fused embossed relief:
flat-floored grooves 0.36–0.60 mm deep and 0.8–1.2 mm wide at the 0.21 mm grid;
leaf sprigs ≥ 0.98 mm wide and 0.52–0.70 mm high; daisy medallions 4.9–5.7 mm
across with 0.62 mm disc / 0.60 mm petal grooves / 0.34 mm boss; stones/clods
are low faceted lumps (0.34–0.85 mm). There are no thin free walls, no
overhangs and no standing stems — everything is attached over its whole
footprint, so it prints robustly and miniatures stand on it (R1.1, R1.2,
R7.13). As-built plates under the deepest hollow are 0.86–1.04 mm.

**Colour.** These floors are **region-painted**: each builder labels every
placed vertex with a semantic material token and `src/materials.py` owns the
palette (`REGION_TOKENS` / `REGION_PALETTE`, hexes copied from the concept MAT
in `canvas/facet.html` / measured `palette.json`). Round-4 water-family tokens
appended last: `water` (#0A4763), `water_deep` (#06344A), `water_light`
(#186A8A), `foam` (#4E97AE), `lily` (#3E7A2E). Round-1 tokens: `soil`,
`wood`, `leaf`, `moss`, `stone`, `pebble`, `pale`, `vein`. Round-2 additions:
`moss_dark` (olive turf base), `gold` (daisy centres), `damp`
(earth hollows), `earth` (packed-earth ground), `clay` (clay clods). Printer
pass: `bedrock` (darker grey slab, appended last so existing token ids do not
move), with `cliff` (dark granite chips/pits) and `moss_wall` (bedrock
cushions) reused from the wall palette. Region
paint only covers the decorated top (local z >= 0; turf/earth use a per-vertex
`base_field` for the heightfield top), so the plate rim and locating skirt keep
the base colour; raised features paint only above their local z (`zmin`), and
the cut face at the rim stays base-coloured.

**Grid — modelled, never painted (R7.15).** The 5-ft division is cut with the
**shared house major-joint profile** (`geo.grid_channel_cuts`, the same cutter
`floor_plain`, `floor_rock`, `floor_mosaic` etc. use): a 0.8 mm flat-bottom
channel (floor 0.12 mm above the plate top), bevelled shoulders opening to
2.8 mm at the walkable plane, and a vertical slot of the same 2.8 mm width
carried straight up through any raised feature that crosses the line. The soil
heightfield is flattened in a 3 mm shoulder strip along both interior lines
(`_GRID_SHOULDER_BASE`) so the modelled bevel lands at one consistent level.
**Nothing in the palette paints the grid**: the old dark joint paint strip was
removed. `concept/built_floors_clay.png` shows the untextured print STLs —
the 2×2 squares read from geometry alone. There is no tray-like flat border
ring: the periodic pattern runs right to the 50.5 mm rim (wrapped features
match the neighbour tile across the 0.3 mm seam, as in
`concept/repeat_floors.png`).

All five built floors pass the standing gates: watertight, one body, declared
height, rim/skirt/socket band, no base clash, grid relief (R7.15: 100 % of
sampled points clear on both interior lines), relief >= 0.8 mm and plate >=
0.6 mm (R1.1). **Build result: 800/800 invariants hold** (after adding the
round-2 trio; five members in `nature2`).

Boards — round-1 kept floors:

- `concept/concept_vs_built.png` — selected 2D variant | built top | macro | iso
  for `floor_litter` and `floor_bedrock`.
- `concept/built_floors_board.png` — the two canonical set screenshots.
- `concept/built_floors_angles.png` — iso / top / rake / macro per kept floor.
- `concept/built_floors_clay.png` — untextured STL (clay) top + iso per kept
  floor: proof that the 5-ft grid and relief are modelled in the print.
- `.claude/renders/small/built_floor_<name>_{front,side,bottom,sec_iso,sec_mid,silhouette}.png`
  — remaining angles, plus `tmp/nature2/variants/*.png` for the round-1 source.

Boards — printer-pass built floors (all five: `floor_litter`, `floor_bedrock`,
`floor_grass`, `floor_earth`, `floor_meadow`):

- `concept/round2_built_board.png` — canonical renders of the five built tiles
  (litter v1, moss v2 as `floor_bedrock`, grass A, dirt A as `floor_earth`,
  meadow A) with treatments/heights/counts.
- `concept/round2_built_angles.png` — iso / macro / top per built floor.
- `concept/round2_built_clay.png` — **colour removed**: region-paint iso | clay
  iso | clay macro for each of the five floors (the 3D-texture evidence board;
  generator `tmp/nature2/built_r2_clay_board.py`; the material-grey source GLB
  is made by `python src/art_flow.py clay-glb web/nature2.glb` and is
  temporary/gitignored — delete it afterwards).
- `sets/nature2/img/floor_{litter,bedrock,grass,earth,meadow}.png` — canonical
  screenshots; `.claude/renders/small/n2_floor_<name>_{front,side,bottom,iso,top,rake,macro,...}.png`
  (painted) and `clay2_floor_<name>_*.png` (clay) — full `shoot.py` angle sets.
  Regenerate the colour boards with `tmp/nature2/built_r2_board.py`.
- Blind read history: pre-printer-pass painted read
  (`tmp/verify/nature2_r2_floors/`): grass 4, earth 3, meadow 5; pre-printer-
  pass clay (`nature2_r2_clay5`): 2/2/2. First printer pass `p3` (4–5 mm mesh):
  painted 3/3/4, clay 3/3.5/3 — superseded. Final printer pass `p4`/`p5`:
  see the printer-pass blind-read summary above and
  `tmp/verify/nature2_p4_*` + `nature2_p5_bedrock_painted`.

Round-2 concept art (grass / dirt / meadow — now built as above):

- `concept/round2_tiles_board.png` — hero 3-up (grass v0, dirt v0, meadow v0).
- `concept/round2_floors_variants.png` — all 5 variants for each of the 3
  candidates (`floor_grass`, `floor_dirt`, `floor_meadow`).
- `concept/round2_repeat_floors.png` — v0 of each tiled 2×2 (seam proof).
- `concept/round2_iso_floors.png` — isometric 3D-read sheet (v2: relief
  heightfield + printable chunky tufts): grass/dirt/meadow × 3 treatments each
  (grass A low printable turf clumps, B shaggy windswept tufts, C big fused
  tussocks + thick seed heads; dirt A packed + cracks, B stony, C twin wavy
  ruts cut into ground; meadow A white daisy drifts, B golden buttercups,
  C thick seed heads + clover + tiny whites).
- `concept/round2_iso_hero.png` — draft hero read (grass A, dirt B, meadow A).
- source variants: `tmp/nature2/variants2/` (top-down) and
  `tmp/nature2/iso_concept/` (isometric plates); regenerate with
  `tmp/nature2/variants2.py` / `tmp/nature2/iso_sweep.py` / `iso_hero.py`
  (`render_iso.py --shape floor_grass|floor_dirt|floor_meadow --variant N`).

Still to do: build the surviving wall and prop concepts in print geometry, and
iterate on the round-2 floors if further treatments (windswept grass, stony
dirt B, buttercup/seed-head meadow) are wanted.

## Floor tiling

The floor patterns are built to **repeat across tiles**:

- roots are periodic curves (`sin` with integer cycles) so they meet themselves
  at every edge; wrapped copies cover the seam;
- leaves, grit and rock lumps are drawn with wrapped copies as well;
- the base fills the canvas edge to edge, with no perimeter border and no edge
  vignette — the only intentional line is the 5-ft grid, which continues across
  tiles (and is modelled in the print as the shared chamfered joint channel);
- rocks are drawn **after** the roots, so roots pass under them instead of
  lying on top.

Proof: `concept/repeat_floors.png` (each floor tiled 2×2). The printed surfaces
keep that edge-to-edge pattern (wrapped copies match at the rim, no flat border
ring), with the locating skirt only below the plate.

A renderer bug was fixed here: the soil material marker was `[255,255,128]`,
which failed every decode branch and defaulted to **wood**, washing out every
soil-based floor. Soil is now `[255,255,200]`.

## Selected concept variants

Five structural variants were rendered per type; the picks are:

| family | picks |
|---|---|
| floors (built) | `floor_litter` v1 (dense carpet), `floor_moss` v2 (mossy bedrock -> `floor_bedrock`), round-2 iso: grass A (`floor_grass`), dirt A (-> `floor_earth`), meadow A (`floor_meadow`) |
| floors (round 2, other treatments not built) | `floor_grass` v0–v4, `floor_dirt` v0–v4, `floor_meadow` v0–v4 (`concept/round2_floors_variants.png`); iso B/C treatments in `concept/round2_iso_floors.png` |
| walls | `wall_boulder` v2 (low outcrop ledge), `wall_log` v2 (three logs), `wall_brush` v3 (dense bushes) |

`floor_path` and `floor_roots` (round-1 picks) were dropped and replaced by the
round-2 round. Comparison sheets: `concept/variant_floors.png`,
`concept/variant_walls.png`, `concept/round2_floors_variants.png`.
Regenerate any pick with `render_shape.py --variant N`.

## Blind-read status (concept stage)

Four fresh blind rounds on neutral plates (no filename, no theme, no spec). Full
guesses, confidences and interrogation answers: `tmp/nature2/blind/verdict.md`.
This is a **form-communication** check on the drawings, not the R7.14 print gate.

> **Note:** rounds 1–4 verified the earlier masonry concept. Rounds 5–7 tested
> the raw-nature rebuild. Floors and props read; the four walls read as
> **natural banks** (0.45–0.60) but cannot be told from ground strips in flat
> elevation. The wall forms are approved as material + silhouette; thickness and
> height must be proved as **3D blockouts** before print modelling. A wall
> blockout is the next gate, not another 2D plate.

| round | what it caught |
|---|---|
| 1 | bush read as ground cover; litter as grass; roots as gravel; boulder as a slab; two wall ambiguities |
| 2 | roots still a "woven mat"; boulder cracks read as a face; floating moss in the breach; edge nubs |
| 3 | **walls read as floor slabs** — no thickness cue; roots still hooks; path blotches unreadable |
| 4 | **6/6 floor/wall/prop**; walls 0.88–0.93; boulder 0.90; floors 0.85 |

Carried into geometry:

1. **`floor2_roots` vs deadfall.** The current plate reads as fallen branches
   (0.60 on contents), not roots. Decide before modelling: either name it
   `floor2_deadfall`, or embed the roots and join them to a root mass so they
   are not loose sticks. Do not ship the name and the read disagreeing.
2. **`floor2_path` ruts.** Continuous shallow depressions across the grid joint,
   with grit inside — not per-quadrant ridges. The 2D plate draws them as bands;
   the mesh must carry the concavity.
3. **Wall height is not the full 12.7 mm by default.** The approved forms are
   low, irregular barriers: a boulder mound, stacked logs, bush clumps. Model the
   natural height, then check it still blocks line of sight at the table.
4. **Wall depth** is still a concept cue only. The printed depth comes from the
   `base_swall` well, not the 2.5D offset silhouette.

## Wall blockouts (3D form gate)

Script: `sets/nature2/src/wall_blockout.py` → `tmp/nature2/blockout/*.glb`.
All three are watertight single bodies. **Footprints are no longer uniform:**
the log keeps the thin 12.7 mm wall-base strip, while the boulder outcrop and
the bush thicket use a **50.8 × 25.4 mm** footprint so the natural masses are
wide and round instead of an oblong bar.

| piece | dims (mm) | final blind read (3/4, neutral) |
|---|---|---|
| `wall_boulder` | 50.8 × 25.4 × 24.0 | cluster of faceted boulders + rubble, **obstacle / low cover** — 0.80 (alt: rocky ground tile) |
| `wall_log` | 50.8 × 12.7 × 32.2 | stacked-log wall with angled stakes and lash bands, **log barricade/barrier** — 0.88 |
| `wall_brush` | 50.8 × 25.4 × 27.3 | grove of short-trunked trees with undergrowth, **wooded area terrain / concealment** — 0.93 |

**Iteration history (3D blockouts):**

- **Boulder**: smooth ovals on a ridge (0.50) → faceted rocks (0.55) → stacked
  tiers on a flat 12.7 mm slab (0.60) → skirt chunks + fracture grooves (0.85) →
  freed from the thin strip to a wide 50.8 × 25.4 rounded cluster (0.80, clear
  boulders; reads as a freestanding obstacle rather than rocky ground).
- **Log**: 3 logs + stubs + end rings (0.60) → pointed stakes (0.70) → angled
  round-shaft stakes + lash bands + lowered profile (0.88). Unchanged by the
  footprint change — logs are naturally linear.
- **Brush**: trees on tall stems (0.75) → lowered bushes (0.65) → rosettes
  (0.60) → grey base (0.65) → earth base (0.55) → tall hedge (0.70) → merged
  hedge (0.60) → freed from the thin strip to a wide staggered 50.8 × 25.4
  thicket (0.93, reads as a small grove with undergrowth).

**Verdict / base implication:** the log is the true wall-base barrier
(`base_swall_2x1`). The boulder outcrop and bush thicket are now wider natural
**obstacle / area-terrain pieces** (50.8 × 25.4 footprint, e.g. a 2×1 tile area
or `base_floor_half`), which is what lets them be round and irregular rather
than thin. Blind kits and renders: `tmp/nature2/blockout/`, `.claude/renders/`.

`concept/blockout_board.png` shows each piece in **3/4 iso, front, side and top**
with a 25.4 mm scale cube. Full-size views:
`.claude/renders/small/blk_<piece>_<view>.png`.

## Open questions before geometry

1. **Mushroom cluster**: one body or three? One body is simpler to gate; three
   reads better but needs a shared base mound.
2. **Root floor**: do the roots pass *under* the grid joint (concept) or get cut
   by it (simpler)? Under is the better read and the harder mesh.
3. **Wall depth**: the concept is elevation only. The wall surface depth must
   match the `base_swall` well; confirm against `docs/BASES.md` before modelling.
4. **Tree canopy gap**: the single sky bite helps the read but creates a thin
   bridge in the mesh; either thicken it or drop it for print.
5. **Stone palette**: needs a real sample from the wall board before
   `palette.json` is complete.
