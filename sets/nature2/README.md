# Nature II (art-first woodland) set (`nature2`)

The art-first woodland set (docs/reference/nature2/README.md). Its floors are **surfaces** on `base_floor`, like every other floor: a dense leaf-litter carpet, mossy bedrock with pebble chips and cushions, round-2 low-relief textured turf (stitched comb grooves, quilted leaf patches, crosshatch moss cushions), crisscross-crackled packed earth with rippled damp hollows and low stones/clods, and a daisy meadow with flat embossed flower medallions. The round-4 water family adds a tileable open-water tile with sculpted rolling 3D waves (no pads), a corner-pond tile whose water fills one corner inside a mossy bank (rotating tiles builds ponds of any size) with stones, reed fans, pads and a lily blossom, and a riverbank tile whose wavy shore joins grass/earth to the same open water. Its three natural **wall surfaces** ride `base_swall_2x1`: a mossy boulder outcrop on an earth/rubble bank, a lashed stacked-log barricade with stakes and sawn end grain, and a forest thicket on gnarled woody stems. Every pattern is tileable across the 50.8 mm tile and carries the 5-ft grid channel (R7.15).

**11 members.** One GLB: `web/nature2.glb`. The screenshots below are isolated renders of that GLB; the print files sit beside them in `sets/nature2/stl/`. Bulk preset `nature2-set` (mapping in `web/sets.json`).

| part | what it is | size X x Y x Z (mm) | base needed | screenshot |
|---|---|---|---|---|
| `floor_bedrock` | nature2 floor surface | 50.5 x 50.5 x 4.9 | `base_floor` | ![floor_bedrock](img/floor_bedrock.png) |
| `floor_earth` | nature2 floor surface | 50.5 x 50.5 x 5.5 | `base_floor` | ![floor_earth](img/floor_earth.png) |
| `floor_grass` | nature2 floor surface | 50.5 x 50.5 x 4.8 | `base_floor` | ![floor_grass](img/floor_grass.png) |
| `floor_litter` | nature2 floor surface | 50.5 x 50.5 x 4.7 | `base_floor` | ![floor_litter](img/floor_litter.png) |
| `floor_meadow` | nature2 floor surface | 50.5 x 50.5 x 5.4 | `base_floor` | ![floor_meadow](img/floor_meadow.png) |
| `floor_pond` | nature2 floor surface | 50.5 x 50.5 x 5.9 | `base_floor` | ![floor_pond](img/floor_pond.png) |
| `floor_riverbank` | nature2 floor surface | 50.5 x 50.5 x 5.6 | `base_floor` | ![floor_riverbank](img/floor_riverbank.png) |
| `floor_water` | nature2 floor surface | 50.5 x 50.5 x 5.1 | `base_floor` | ![floor_water](img/floor_water.png) |
| `wall_boulder` | nature2 wall surface | 50.8 x 19.9 x 30.4 | `base_swall_2x1` | ![wall_boulder](img/wall_boulder.png) |
| `wall_brush` | nature2 wall surface | 50.8 x 16.6 x 30.4 | `base_swall_2x1` | ![wall_brush](img/wall_brush.png) |
| `wall_log` | nature2 wall surface | 50.8 x 13.4 x 30.4 | `base_swall_2x1` | ![wall_log](img/wall_log.png) |

---

Generated from the part registries by `src/build.py` - do not edit the table by hand (R8.1). Grouping rules and the completeness gate: [`docs/SETS.md`](../../docs/SETS.md). Regenerate the screenshots with `python src/shoot_sets.py`.
