# Connector catalogue set (`generic`)

One connector catalogue, no duplicates (docs/BASES.md). A **generated** row is a frame we build (`base_floor*`, `base_swall_*`, the curved platform corner): envelope, flex sockets and (for a wall base) the two locating bosses, nothing else. An **imported** row is an OpenForge 2.0 reference base we do not generate, shipped unmodified and attributed in NOTICE.md. Every styled piece is a **surface** that glues onto one of these, so this is the set you print first and reuse. A 2x2 floor base is hollow with a through-well; a wall base is solid with two low locating bosses on top that drop into blind pockets in the wall foot while glue sets. Magnets go in before the surface goes on (docs/OPENFORGE-SPEC.md). Where a size exists in both, it appears once: the two are the same connector by contract (measured, not assumed), so the imported twin is not listed beside ours - the *contract-identical to* column states the equivalence.

**26 members.** One GLB: `web/generic.glb`. The screenshots below are isolated renders of that GLB; the print files sit beside them in `sets/generic/stl/`. Bulk preset `generic-set` (mapping in `web/sets.json`).

| part | what it is | size X x Y x Z (mm) | contract-identical to | base needed | screenshot |
|---|---|---|---|---|---|
| `base_floor` | connector base | 50.8 x 50.8 x 6.0 | `of_2x2` | - | ![base_floor](img/base_floor.png) |
| `base_floor_4x1` | connector base | 101.6 x 25.4 x 6.0 | `of_4x1` | - | ![base_floor_4x1](img/base_floor_4x1.png) |
| `base_floor_half` | connector base | 50.8 x 25.4 x 6.0 | `of_2x1` | - | ![base_floor_half](img/base_floor_half.png) |
| `base_floor_small` | connector base | 25.4 x 25.4 x 6.0 | `of_1x1` | - | ![base_floor_small](img/base_floor_small.png) |
| `base_platform_corner_round` | connector base | 50.8 x 50.8 x 6.0 | — ours, no reference part | - | ![base_platform_corner_round](img/base_platform_corner_round.png) |
| `base_swall_1x1` | separate-wall connector base | 25.4 x 12.7 x 7.0 | — ours, no reference part | - | ![base_swall_1x1](img/base_swall_1x1.png) |
| `base_swall_2x1` | separate-wall connector base | 50.8 x 12.7 x 7.0 | — ours, no reference part | - | ![base_swall_2x1](img/base_swall_2x1.png) |
| `base_swall_3x1` | separate-wall connector base | 76.2 x 12.7 x 7.0 | — ours, no reference part | - | ![base_swall_3x1](img/base_swall_3x1.png) |
| `base_swall_4x1` | separate-wall connector base | 101.6 x 12.7 x 7.0 | — ours, no reference part | - | ![base_swall_4x1](img/base_swall_4x1.png) |
| `of_1x2` | imported OpenForge base (unmodified) | 25.4 x 50.8 x 6.0 | — imported, no generated twin | - | ![of_1x2](img/of_1x2.png) |
| `of_1x3` | imported OpenForge base (unmodified) | 25.4 x 76.2 x 6.0 | — imported, no generated twin | - | ![of_1x3](img/of_1x3.png) |
| `of_1x4` | imported OpenForge base (unmodified) | 25.4 x 101.6 x 6.0 | — imported, no generated twin | - | ![of_1x4](img/of_1x4.png) |
| `of_2x3` | imported OpenForge base (unmodified) | 50.8 x 76.2 x 6.0 | — imported, no generated twin | - | ![of_2x3](img/of_2x3.png) |
| `of_2x4` | imported OpenForge base (unmodified) | 50.8 x 101.6 x 6.0 | — imported, no generated twin | - | ![of_2x4](img/of_2x4.png) |
| `of_3x1` | imported OpenForge base (unmodified) | 76.2 x 25.4 x 6.0 | — imported, no generated twin | - | ![of_3x1](img/of_3x1.png) |
| `of_3x2` | imported OpenForge base (unmodified) | 76.2 x 50.8 x 6.0 | — imported, no generated twin | - | ![of_3x2](img/of_3x2.png) |
| `of_3x3` | imported OpenForge base (unmodified) | 76.2 x 76.2 x 6.0 | — imported, no generated twin | - | ![of_3x3](img/of_3x3.png) |
| `of_3x4` | imported OpenForge base (unmodified) | 76.2 x 101.6 x 6.0 | — imported, no generated twin | - | ![of_3x4](img/of_3x4.png) |
| `of_4x2` | imported OpenForge base (unmodified) | 101.6 x 50.8 x 6.0 | — imported, no generated twin | - | ![of_4x2](img/of_4x2.png) |
| `of_4x3` | imported OpenForge base (unmodified) | 101.6 x 76.2 x 6.0 | — imported, no generated twin | - | ![of_4x3](img/of_4x3.png) |
| `of_4x4` | imported OpenForge base (unmodified) | 101.6 x 101.6 x 6.0 | — imported, no generated twin | - | ![of_4x4](img/of_4x4.png) |
| `of_6x6` | imported OpenForge base (unmodified) | 152.4 x 152.4 x 6.0 | — imported, no generated twin | - | ![of_6x6](img/of_6x6.png) |
| `of_6x6_grid` | imported OpenForge base (unmodified) | 152.4 x 152.4 x 6.0 | — imported, no generated twin | - | ![of_6x6_grid](img/of_6x6_grid.png) |
| `of_electronics_2x2` | imported OpenForge base (unmodified) | 50.8 x 50.8 x 6.0 | — imported, no generated twin | - | ![of_electronics_2x2](img/of_electronics_2x2.png) |
| `of_notch_3x3` | imported OpenForge base (unmodified) | 76.2 x 76.2 x 6.0 | — imported, no generated twin | - | ![of_notch_3x3](img/of_notch_3x3.png) |
| `of_notch_4x4` | imported OpenForge base (unmodified) | 101.6 x 101.6 x 6.0 | — imported, no generated twin | - | ![of_notch_4x4](img/of_notch_4x4.png) |

---

Generated from the part registries by `src/build.py` - do not edit the table by hand (R8.1). Grouping rules and the completeness gate: [`docs/SETS.md`](../../docs/SETS.md). Regenerate the screenshots with `python src/shoot_sets.py`.
