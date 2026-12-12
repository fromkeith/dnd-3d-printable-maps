# Generic connector bases set (`generic`)

The unstyled connector frames: envelope, flex sockets and the slide-on rib, nothing else (docs/BASES.md). Every styled piece is a **surface** that glues or slides onto one of these, so this is the set you print first and reuse. A 2x2 floor base is hollow with a through-well; a wall base is solid with the dovetail rib on top. Magnets go in before the surface goes on (docs/OPENFORGE-SPEC.md). These are the connector frames we print; where a size also exists in the imported OpenForge set, the two are geometrically the same part (gated by the contract-identity column below), so either will mate; the rest are ours.

**11 members.** One GLB: `web/generic.glb`. The screenshots below are isolated renders of that GLB. Bulk preset `generic-set` (mapping in `web/sets.json`).

| part | what it is | size X x Y x Z (mm) | contract-identical to | base needed | screenshot |
|---|---|---|---|---|---|
| `base_dais` | connector base | 50.8 x 50.8 x 6.0 | `of_2x2` | - | ![base_dais](img/base_dais.png) |
| `base_floor` | connector base | 50.8 x 50.8 x 6.0 | `of_2x2` | - | ![base_floor](img/base_floor.png) |
| `base_floor_4x1` | connector base | 101.6 x 25.4 x 6.0 | `of_4x1` | - | ![base_floor_4x1](img/base_floor_4x1.png) |
| `base_floor_half` | connector base | 50.8 x 25.4 x 6.0 | `of_2x1` | - | ![base_floor_half](img/base_floor_half.png) |
| `base_floor_small` | connector base | 25.4 x 25.4 x 6.0 | `of_1x1` | - | ![base_floor_small](img/base_floor_small.png) |
| `base_platform` | connector base | 50.8 x 50.8 x 6.0 | `of_2x2` | - | ![base_platform](img/base_platform.png) |
| `base_platform_corner_round` | connector base | 50.8 x 50.8 x 6.0 | — ours, no reference part | - | ![base_platform_corner_round](img/base_platform_corner_round.png) |
| `base_swall_1x1` | separate-wall connector base | 25.4 x 12.7 x 7.8 | — ours, no reference part | - | ![base_swall_1x1](img/base_swall_1x1.png) |
| `base_swall_2x1` | separate-wall connector base | 50.8 x 12.7 x 7.8 | — ours, no reference part | - | ![base_swall_2x1](img/base_swall_2x1.png) |
| `base_swall_3x1` | separate-wall connector base | 76.2 x 12.7 x 7.8 | — ours, no reference part | - | ![base_swall_3x1](img/base_swall_3x1.png) |
| `base_swall_4x1` | separate-wall connector base | 101.6 x 12.7 x 7.8 | — ours, no reference part | - | ![base_swall_4x1](img/base_swall_4x1.png) |

---

Generated from the part registries by `src/build.py` - do not edit the table by hand (R8.1). Grouping rules and the completeness gate: [`docs/SETS.md`](../../docs/SETS.md). Regenerate the screenshots with `python src/shoot_sets.py`.
