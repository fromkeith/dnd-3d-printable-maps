# Template surfaces set (`template`)

Plain surfaces with no theme relief (docs/OPENFORGE-SPEC.md). They are the reference geometry: a 2x2 floor top drops into the base well, 1-wide tops are flat and glued, and the wall bodies drop onto `base_swall_<n>x1` over two locating bosses and are glued. Make a themed piece by decorating a template, never by adding a connector to a top.

**7 members.** One GLB: `web/template.glb`. The screenshots below are isolated renders of that GLB; the print files sit beside them in `sets/template/stl/`. Bulk preset `template-set` (mapping in `web/sets.json`).

| part | what it is | size X x Y x Z (mm) | base needed | screenshot |
|---|---|---|---|---|
| `template_floor_1x1` | plain floor surface | 25.1 x 25.1 x 5.0 | `base_floor_small` | ![template_floor_1x1](img/template_floor_1x1.png) |
| `template_floor_2x1` | plain floor surface | 50.5 x 25.1 x 5.0 | `base_floor_half` | ![template_floor_2x1](img/template_floor_2x1.png) |
| `template_floor_2x2` | plain floor surface | 50.5 x 50.5 x 7.0 | `base_floor` | ![template_floor_2x2](img/template_floor_2x2.png) |
| `template_wall_1x1` | plain wall surface | 25.4 x 12.7 x 30.4 | `base_swall_1x1` | ![template_wall_1x1](img/template_wall_1x1.png) |
| `template_wall_2x1` | plain wall surface | 50.8 x 12.7 x 30.4 | `base_swall_2x1` | ![template_wall_2x1](img/template_wall_2x1.png) |
| `template_wall_3x1` | plain wall surface | 76.2 x 12.7 x 30.4 | `base_swall_3x1` | ![template_wall_3x1](img/template_wall_3x1.png) |
| `template_wall_4x1` | plain wall surface | 101.6 x 12.7 x 30.4 | `base_swall_4x1` | ![template_wall_4x1](img/template_wall_4x1.png) |

---

Generated from the part registries by `src/build.py` - do not edit the table by hand (R8.1). Grouping rules and the completeness gate: [`docs/SETS.md`](../../docs/SETS.md). Regenerate the screenshots with `python src/shoot_sets.py`.
