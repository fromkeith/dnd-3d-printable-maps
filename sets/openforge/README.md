# OpenForge reference set set (`openforge`)

The imported OpenForge 2.0 magnetic+flex reference set (`assets/openforge/`, measured in docs/OPENFORGE-SPEC.md) plus our separate-wall bases. The `base_swall_*` connectors are the wall side of the same system: they carry the flex sockets on the floor-edge line and the dovetail rib a wall surface slides onto, so they ship with the imported set rather than with the floor bases.

**25 members.** One GLB: `web/openforge.glb`. The screenshots below are isolated renders of that GLB. Bulk preset `openforge-set` (mapping in `web/sets.json`).

| part | what it is | size X x Y x Z (mm) | base needed | screenshot |
|---|---|---|---|---|
| `base_swall_1x1` | separate-wall connector base | 25.4 x 12.7 x 7.8 | - | ![base_swall_1x1](img/base_swall_1x1.png) |
| `base_swall_2x1` | separate-wall connector base | 50.8 x 12.7 x 7.8 | - | ![base_swall_2x1](img/base_swall_2x1.png) |
| `base_swall_3x1` | separate-wall connector base | 76.2 x 12.7 x 7.8 | - | ![base_swall_3x1](img/base_swall_3x1.png) |
| `base_swall_4x1` | separate-wall connector base | 101.6 x 12.7 x 7.8 | - | ![base_swall_4x1](img/base_swall_4x1.png) |
| `of_1x1` | imported OpenForge base | 25.4 x 25.4 x 6.0 | - | ![of_1x1](img/of_1x1.png) |
| `of_1x2` | imported OpenForge base | 25.4 x 50.8 x 6.0 | - | ![of_1x2](img/of_1x2.png) |
| `of_1x3` | imported OpenForge base | 25.4 x 76.2 x 6.0 | - | ![of_1x3](img/of_1x3.png) |
| `of_1x4` | imported OpenForge base | 25.4 x 101.6 x 6.0 | - | ![of_1x4](img/of_1x4.png) |
| `of_2x1` | imported OpenForge base | 50.8 x 25.4 x 6.0 | - | ![of_2x1](img/of_2x1.png) |
| `of_2x2` | imported OpenForge base | 50.8 x 50.8 x 6.0 | - | ![of_2x2](img/of_2x2.png) |
| `of_2x3` | imported OpenForge base | 50.8 x 76.2 x 6.0 | - | ![of_2x3](img/of_2x3.png) |
| `of_2x4` | imported OpenForge base | 50.8 x 101.6 x 6.0 | - | ![of_2x4](img/of_2x4.png) |
| `of_3x1` | imported OpenForge base | 76.2 x 25.4 x 6.0 | - | ![of_3x1](img/of_3x1.png) |
| `of_3x2` | imported OpenForge base | 76.2 x 50.8 x 6.0 | - | ![of_3x2](img/of_3x2.png) |
| `of_3x3` | imported OpenForge base | 76.2 x 76.2 x 6.0 | - | ![of_3x3](img/of_3x3.png) |
| `of_3x4` | imported OpenForge base | 76.2 x 101.6 x 6.0 | - | ![of_3x4](img/of_3x4.png) |
| `of_4x1` | imported OpenForge base | 101.6 x 25.4 x 6.0 | - | ![of_4x1](img/of_4x1.png) |
| `of_4x2` | imported OpenForge base | 101.6 x 50.8 x 6.0 | - | ![of_4x2](img/of_4x2.png) |
| `of_4x3` | imported OpenForge base | 101.6 x 76.2 x 6.0 | - | ![of_4x3](img/of_4x3.png) |
| `of_4x4` | imported OpenForge base | 101.6 x 101.6 x 6.0 | - | ![of_4x4](img/of_4x4.png) |
| `of_6x6` | imported OpenForge base | 152.4 x 152.4 x 6.0 | - | ![of_6x6](img/of_6x6.png) |
| `of_6x6_grid` | imported OpenForge base | 152.4 x 152.4 x 6.0 | - | ![of_6x6_grid](img/of_6x6_grid.png) |
| `of_electronics_2x2` | imported OpenForge base | 50.8 x 50.8 x 6.0 | - | ![of_electronics_2x2](img/of_electronics_2x2.png) |
| `of_notch_3x3` | imported OpenForge base | 76.2 x 76.2 x 6.0 | - | ![of_notch_3x3](img/of_notch_3x3.png) |
| `of_notch_4x4` | imported OpenForge base | 101.6 x 101.6 x 6.0 | - | ![of_notch_4x4](img/of_notch_4x4.png) |

---

Generated from the part registries by `src/build.py` - do not edit the table by hand (R8.1). Grouping rules and the completeness gate: [`docs/SETS.md`](../../docs/SETS.md). Regenerate the screenshots with `python src/shoot_sets.py`.
