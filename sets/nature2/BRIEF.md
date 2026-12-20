# `nature2` — set brief

**Method:** art-first. Reference board → concept sheets → part spec → geometry.
The first nature kit was text-first; this set exists to test whether starting
from art produces stronger, more readable props.

**Biome:** temperate woodland, second pass — deciduous oak/beech/birch, ferns,
leaf litter, moss, damp soil, broken stone. Same biome as `nature` on purpose,
so the two *methods* are what differ.

**Status:** reference/palette/concept/blockouts ✅ · 3D wall blockouts ✅ ·
**print geometry: eight floors + three wall surfaces built & registered ✅** —
`floor_litter` + `floor_bedrock` (round 1), the round-2 trio `floor_grass`,
`floor_earth` (concept `floor_dirt` A) + `floor_meadow`, the round-4 water
family `floor_water`, `floor_pond`, `floor_riverbank`, and round-3 walls
`wall_boulder`, `wall_log`, `wall_brush` (all surfaces on `base_swall_2x1`;
gates pass **1108/1108 invariants hold**) · `floor_path` + `floor_roots` dropped
after print review · round-2 concept art: 5 top-down variants each
(`concept/round2_floors_variants.png`) + isometric 3D-read art
(`concept/round2_iso_floors.png`, `concept/round2_iso_hero.png`); built renders
`concept/round2_built_board.png` / `concept/round2_built_angles.png`; colour-
removed clay pass `concept/round2_built_clay.png` (all five floors at 240²:
flat-floored top-hat grooves ≥ 0.8–1.2 mm wide × 0.36–0.60 mm deep — weave/
stitch turf, quilted pillows, diamond crosshatch + dimples, stipple pits,
incised crackle, damp mini-waves, cut cracks, flat daisy medallions; heights
above base litter 2.7, bedrock 2.9, grass 2.8, earth 3.5, meadow 3.4 mm;
printer-pass blind reads `tmp/verify/nature2_p4_*` + `nature2_p5_bedrock_painted`:
painted grass 4/4, earth 3.5/3.5, meadow 5/4.5, litter 3, bedrock 4/4/3 after
the darker `bedrock` slab + `cliff` chips; clay trio 3/4/3.5 and under 4/3–4) ·
**round-4 water family v2** `floor_water` (3.11 mm), `floor_pond` (3.89 mm), `floor_riverbank` (3.63 mm): same water plane 2.3 mm above base + same periodic sculpted 3D wave field (3 warped wave trains 8.35/6.67/8.03 mm, ~1.1-1.4 mm crest-to-trough); floor_water = tileable open water, NO lily pads, ripple wavelets around a pebble; floor_pond = CORNER pond (water fills -X/-Y corner, land in 3 quadrants, rotate tiles for dynamic water bodies), 2 pads + blossom, bank step, stones, reeds, sprigs; floor_riverbank = land +Y / water -Y, periodic wavy shore, 0.84 mm step, waves, pads/stones/reeds; concepts `concept/round4_water_*` (earlier direction, superseded by human revision); built boards `concept/round4_water_built_{board,angles,clay}.png`; blind reads: painted `tmp/verify/nature2_r11_waves_painted` (water 4, pond 4, riverbank 3.5-4.5), clay `nature2_r11_waves_clay` (3 / 2-3 / 2; clay gap logged) · walls built renders
`concept/round3_walls_board.png` / `round3_walls_angles.png` (blind reads
`tmp/verify/nature2_walls2/blind/verdict.md`: boulder 4/5, log 5/5, thicket
4/5) · props print geometry ⏳

## Families this set will cover

Not final part names — those come out of `docs/reference/nature2/PROPS.md`
after the concept art is read. The families are fixed by the map's needs:

| family | what it must do | rides |
|---|---|---|
| floor | walkable ground with a readable 5-ft division: leaf litter, mossy bedrock, relief-turf grass, packed earth, daisy meadow, open water, enclosed pond, riverbank (all eight built) | `base_floor` |
| wall | a low boundary that reads as raw terrain, not construction: a rock outcrop ledge, a stacked-log barrier, or a few large bushes | `base_swall_<n>x1` |
| tree | a whole tree, trunk + canopy, verified **assembled** | none (floor dressing) |
| scatter | fern clump, grass tuft, low shrub, mushroom cluster, cut stump, fallen log, mossy boulder | none (glue-in) |

## Contracts it inherits (no new spec)

- 50.8 mm tile, 25.4 mm grid; floors are **surfaces** on `base_floor` and show
  the grid relief (`R7.15`).
- Walls are **surfaces** on `base_swall_<n>x1`; a corner is two straight walls.
- Every new fit/spec/interface gets a gate in `src/checks.py` the same turn
  (`R7.3`); every part is one connected body (`R7.13`).
- Magnets: the measured OpenForge 2.0 flex socket only
  (`docs/OPENFORGE-SPEC.md`).

## Art gates (what "concept approved" means)

1. Each part has a one-sentence purpose and **one dominant affordance** in its
   silhouette (`docs/SHAPE-GUIDE.md` §2).
2. The concept sheet shows it at one consistent scale next to its neighbours.
3. No text in the generated image; captions live in `PROPS.md`.
4. Colour is never the cue; the form has to read in flat grey.
5. A part that cannot state its affordance in one line is cut before modelling.

## Registration

`nature2` is registered in `SET_ORDER` with `MODULE_RULES["nature2"] =
"nature2"` and the `src/nature2.py` shim, currently holding the five built
floors (`floor_litter`, `floor_bedrock`, `floor_grass`, `floor_earth`,
`floor_meadow`).
