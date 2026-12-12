# Nature set (`nature`)

The nature kit (docs/NATURE-KIT.md). Its floor tiles are **one-piece**: the OpenForge connector is built into the tile, so there is no separate base to print or glue. The tuft, bush, log, tree trunk and canopy are floor dressing and carry no connector.

**9 members.** One GLB: `web/nature.glb`. The screenshots below are isolated renders of that GLB. Bulk preset `nature-set` (mapping in `web/sets.json`).

| part | what it is | size X x Y x Z (mm) | base needed | screenshot |
|---|---|---|---|---|
| `bush` | nature prop | 21.6 x 21.6 x 17.7 | - | ![bush](img/bush.png) |
| `floor_dirt` | one-piece nature floor tile | 50.8 x 50.8 x 7.4 | - | ![floor_dirt](img/floor_dirt.png) |
| `floor_gravel` | one-piece nature floor tile | 50.8 x 50.8 x 7.8 | - | ![floor_gravel](img/floor_gravel.png) |
| `floor_maple` | one-piece nature floor tile | 50.8 x 50.8 x 7.9 | - | ![floor_maple](img/floor_maple.png) |
| `floor_moss` | one-piece nature floor tile | 50.8 x 50.8 x 8.5 | - | ![floor_moss](img/floor_moss.png) |
| `grass_tuft` | nature prop | 6.3 x 6.6 x 8.1 | - | ![grass_tuft](img/grass_tuft.png) |
| `log` | nature prop | 38.7 x 14.2 x 12.0 | - | ![log](img/log.png) |
| `tree_canopy` | tree part | 26.2 x 26.5 x 22.1 | - | ![tree_canopy](img/tree_canopy.png) |
| `tree_trunk` | tree part | 14.2 x 14.9 x 45.0 | - | ![tree_trunk](img/tree_trunk.png) |

---

Generated from the part registries by `src/build.py` - do not edit the table by hand (R8.1). Grouping rules and the completeness gate: [`docs/SETS.md`](../../docs/SETS.md). Regenerate the screenshots with `python src/shoot_sets.py`.
