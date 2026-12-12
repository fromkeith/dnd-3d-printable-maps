# Dwarven Vault set (`dwarven`)

Every styled piece authored in `src/geo.py` for the first map, the **Dwarven Vault**. Floors, walls, doorways, the window, the hearth, the round vault door, the dais and the platforms are **surfaces**; they ride a connector from `generic` (the *base needed* column names it). The door leaves and the vault wheel are the moving parts, and the props stand directly on the finished floor.

**49 members.** One GLB: `web/dwarven.glb`. The screenshots below are isolated renders of that GLB; the print files sit beside them in `sets/dwarven/stl/`. Bulk preset `dwarven-set` (mapping in `web/sets.json`).

| part | what it is | size X x Y x Z (mm) | base needed | screenshot |
|---|---|---|---|---|
| `barrel` | prop | 19.0 x 19.0 x 20.0 | - | ![barrel](img/barrel.png) |
| `brazier` | prop | 21.4 x 21.4 x 20.7 | - | ![brazier](img/brazier.png) |
| `bridge_end_10` | bridge deck surface | 25.4 x 58.8 x 11.0 | `base_floor_half` | ![bridge_end_10](img/bridge_end_10.png) |
| `bridge_end_5` | bridge deck surface | 25.4 x 33.4 x 11.0 | `base_floor_small` | ![bridge_end_5](img/bridge_end_5.png) |
| `bridge_mid_10` | bridge deck surface | 25.4 x 54.0 x 7.6 | `base_floor_half` | ![bridge_mid_10](img/bridge_mid_10.png) |
| `bridge_mid_5` | bridge deck surface | 25.4 x 28.6 x 7.6 | `base_floor_small` | ![bridge_mid_5](img/bridge_mid_5.png) |
| `chest` | prop | 20.0 x 14.1 x 17.0 | - | ![chest](img/chest.png) |
| `column` | column prop | 24.0 x 24.0 x 25.0 | - | ![column](img/column.png) |
| `cupboard` | prop | 28.0 x 13.0 x 30.0 | - | ![cupboard](img/cupboard.png) |
| `dais` | raised dais surface | 50.5 x 50.5 x 19.7 | `base_floor` | ![dais](img/dais.png) |
| `door_jamb` | double-doorway surface | 50.8 x 12.7 x 30.4 | `base_swall_2x1` | ![door_jamb](img/door_jamb.png) |
| `door_leaf` | door leaf (moving part) | 29.4 x 30.4 x 4.4 | - | ![door_leaf](img/door_leaf.png) |
| `door_single_jamb` | single-doorway surface | 50.8 x 12.7 x 30.4 | `base_swall_2x1` | ![door_single_jamb](img/door_single_jamb.png) |
| `door_single_leaf` | single-door leaf (moving part) | 13.4 x 30.4 x 4.4 | - | ![door_single_leaf](img/door_single_leaf.png) |
| `fireplace` | hearth surface | 50.8 x 20.0 x 30.4 | `base_swall_2x1` | ![fireplace](img/fireplace.png) |
| `floor_carpet` | floor surface | 50.5 x 50.5 x 5.7 | `base_floor` | ![floor_carpet](img/floor_carpet.png) |
| `floor_cracked` | floor surface | 50.5 x 50.5 x 7.0 | `base_floor` | ![floor_cracked](img/floor_cracked.png) |
| `floor_grate` | floor surface | 50.5 x 50.5 x 6.0 | `base_floor` | ![floor_grate](img/floor_grate.png) |
| `floor_large` | floor surface | 50.5 x 50.5 x 7.0 | `base_floor` | ![floor_large](img/floor_large.png) |
| `floor_mosaic` | floor surface | 50.5 x 50.5 x 7.0 | `base_floor` | ![floor_mosaic](img/floor_mosaic.png) |
| `floor_plain` | floor surface | 50.5 x 50.5 x 7.0 | `base_floor` | ![floor_plain](img/floor_plain.png) |
| `floor_rock` | floor surface | 50.5 x 50.5 x 7.0 | `base_floor` | ![floor_rock](img/floor_rock.png) |
| `frieze` | frieze insert | 39.2 x 3.2 x 2.8 | - | ![frieze](img/frieze.png) |
| `gold_pile` | prop | 32.0 x 32.0 x 12.8 | - | ![gold_pile](img/gold_pile.png) |
| `platform` | raised platform surface | 50.5 x 50.5 x 19.7 | `base_floor` | ![platform](img/platform.png) |
| `platform_corner_round` | round-corner platform surface | 50.5 x 50.5 x 19.7 | `base_platform_corner_round` | ![platform_corner_round](img/platform_corner_round.png) |
| `sarcophagus` | prop | 40.0 x 20.0 x 19.0 | - | ![sarcophagus](img/sarcophagus.png) |
| `stair` | straight stair | 50.8 x 50.8 x 31.4 | - | ![stair](img/stair.png) |
| `stairs_spiral` | spiral stair | 50.8 x 50.8 x 31.4 | - | ![stairs_spiral](img/stairs_spiral.png) |
| `statue` | prop | 33.5 x 24.0 x 37.5 | - | ![statue](img/statue.png) |
| `table` | prop | 36.0 x 20.0 x 23.0 | - | ![table](img/table.png) |
| `treasure` | prop | 26.0 x 26.0 x 8.5 | - | ![treasure](img/treasure.png) |
| `vault_frame` | round vault-door surface | 50.8 x 12.7 x 30.4 | `base_swall_2x1` | ![vault_frame](img/vault_frame.png) |
| `vault_wheel` | vault wheel (moving part) | 24.4 x 24.4 x 11.7 | - | ![vault_wheel](img/vault_wheel.png) |
| `wall_arch` | wall surface | 50.8 x 13.6 x 30.4 | `base_swall_2x1` | ![wall_arch](img/wall_arch.png) |
| `wall_art` | wall surface | 50.8 x 12.7 x 30.4 | `base_swall_2x1` | ![wall_art](img/wall_art.png) |
| `wall_crypt` | wall surface | 50.8 x 12.7 x 30.4 | `base_swall_2x1` | ![wall_crypt](img/wall_crypt.png) |
| `wall_long` | wall surface | 76.2 x 12.7 x 30.4 | `base_swall_3x1` | ![wall_long](img/wall_long.png) |
| `wall_mossy` | wall surface | 50.8 x 15.3 x 29.8 | `base_swall_2x1` | ![wall_mossy](img/wall_mossy.png) |
| `wall_niche` | wall surface | 50.8 x 12.7 x 30.4 | `base_swall_2x1` | ![wall_niche](img/wall_niche.png) |
| `wall_pilaster` | wall surface | 50.8 x 20.7 x 30.4 | `base_swall_2x1` | ![wall_pilaster](img/wall_pilaster.png) |
| `wall_rubble` | wall surface | 50.8 x 13.5 x 30.4 | `base_swall_2x1` | ![wall_rubble](img/wall_rubble.png) |
| `wall_steel` | wall surface | 50.8 x 14.7 x 30.4 | `base_swall_2x1` | ![wall_steel](img/wall_steel.png) |
| `wall_straight` | wall surface | 50.8 x 12.7 x 30.4 | `base_swall_2x1` | ![wall_straight](img/wall_straight.png) |
| `wall_tiny` | wall surface | 25.4 x 12.7 x 30.4 | `base_swall_1x1` | ![wall_tiny](img/wall_tiny.png) |
| `wall_window` | wall surface | 50.8 x 15.2 x 30.4 | `base_swall_2x1` | ![wall_window](img/wall_window.png) |
| `wall_wood` | wall surface | 50.8 x 13.9 x 30.4 | `base_swall_2x1` | ![wall_wood](img/wall_wood.png) |
| `window_square` | window surface | 50.8 x 12.7 x 30.4 | `base_swall_2x1` | ![window_square](img/window_square.png) |
| `base_stair` | one-piece stair base | 50.8 x 50.8 x 31.4 | - | ![base_stair](img/base_stair.png) |

---

Generated from the part registries by `src/build.py` - do not edit the table by hand (R8.1). Grouping rules and the completeness gate: [`docs/SETS.md`](../../docs/SETS.md). Regenerate the screenshots with `python src/shoot_sets.py`.
