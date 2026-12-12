# Generic connector bases set (`generic`)

The unstyled connector frames: envelope, flex sockets and the slide-on rib, nothing else (docs/BASES.md). Every styled piece is a **surface** that glues or slides onto one of these, so this is the set you print first and reuse. A 2x2 floor base is hollow with a through-well; a wall base is solid with the dovetail rib on top. Magnets go in before the surface goes on (docs/OPENFORGE-SPEC.md).

**8 members.** One GLB: `web/generic.glb`. The screenshots below are isolated renders of that GLB. Bulk preset `generic-set` (mapping in `web/sets.json`).

| part | what it is | size X x Y x Z (mm) | base needed | screenshot |
|---|---|---|---|---|
| `base_dais` | connector base | 50.8 x 50.8 x 6.0 | - | ![base_dais](img/base_dais.png) |
| `base_floor` | connector base | 50.8 x 50.8 x 6.0 | - | ![base_floor](img/base_floor.png) |
| `base_floor_4x1` | connector base | 101.6 x 25.4 x 6.0 | - | ![base_floor_4x1](img/base_floor_4x1.png) |
| `base_floor_half` | connector base | 50.8 x 25.4 x 6.0 | - | ![base_floor_half](img/base_floor_half.png) |
| `base_floor_small` | connector base | 25.4 x 25.4 x 6.0 | - | ![base_floor_small](img/base_floor_small.png) |
| `base_platform` | connector base | 50.8 x 50.8 x 6.0 | - | ![base_platform](img/base_platform.png) |
| `base_platform_corner_round` | connector base | 50.8 x 50.8 x 6.0 | - | ![base_platform_corner_round](img/base_platform_corner_round.png) |
| `base_stair` | connector base | 50.8 x 50.8 x 31.4 | - | ![base_stair](img/base_stair.png) |

---

Generated from the part registries by `src/build.py` - do not edit the table by hand (R8.1). Grouping rules and the completeness gate: [`docs/SETS.md`](../../docs/SETS.md). Regenerate the screenshots with `python src/shoot_sets.py`.
