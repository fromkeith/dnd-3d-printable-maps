# Nature set (`nature`)

The nature kit (docs/NATURE-KIT.md). Its four floors are **surfaces** on `base_floor`, like every other floor: the connector is in the base, each floor declares its own height (the dirt, moss, maple-litter and gravel beds all sit below the walkable plane) and each shows the 5-ft grid. The tuft, bush, log, tree trunk and canopy are floor dressing and carry no connector.

**9 members.** One GLB: `web/nature.glb`. The screenshots below are isolated renders of that GLB; the print files sit beside them in `sets/nature/stl/`. Bulk preset `nature-set` (mapping in `web/sets.json`).

| part | what it is | size X x Y x Z (mm) | base needed | screenshot |
|---|---|---|---|---|
| `bush` | nature prop | 21.6 x 21.6 x 17.7 | - | ![bush](img/bush.png) |
| `floor_dirt` | nature floor surface | 50.5 x 50.5 x 4.8 | `base_floor` | ![floor_dirt](img/floor_dirt.png) |
| `floor_gravel` | nature floor surface | 50.5 x 50.5 x 5.1 | `base_floor` | ![floor_gravel](img/floor_gravel.png) |
| `floor_maple` | nature floor surface | 50.5 x 50.5 x 4.7 | `base_floor` | ![floor_maple](img/floor_maple.png) |
| `floor_moss` | nature floor surface | 50.5 x 50.5 x 6.9 | `base_floor` | ![floor_moss](img/floor_moss.png) |
| `grass_tuft` | nature prop | 6.3 x 6.6 x 8.1 | - | ![grass_tuft](img/grass_tuft.png) |
| `log` | nature prop | 38.7 x 14.2 x 12.0 | - | ![log](img/log.png) |
| `tree_canopy` | tree part | 26.2 x 26.5 x 22.1 | - | ![tree_canopy](img/tree_canopy.png) |
| `tree_trunk` | tree part | 14.2 x 14.9 x 45.0 | - | ![tree_trunk](img/tree_trunk.png) |

---

Generated from the part registries by `src/build.py` - do not edit the table by hand (R8.1). Grouping rules and the completeness gate: [`docs/SETS.md`](../../docs/SETS.md). Regenerate the screenshots with `python src/shoot_sets.py`.
