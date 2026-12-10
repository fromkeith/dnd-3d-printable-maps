# OpenForge 2.0 "magnetic+flex" base — measured spec

Everything here was measured from the reference STL set
(`plain#base+square.*.magnetic+flex.stl`, 21 files, 2023-03-30) by cross-section
and occupancy sampling — not copied from documentation. Figures are mm.

This file is the source of truth for the connector. If a number here disagrees
with `src/params.py`, this file is right and params.py is a bug.

## Why the project changed to this

The project previously used a Ø5.0 × 3.0 mm horizontal bore in the side face.
That is the *older* OpenForge magnetic convention. The flex bases — the current
standard, and what the whole family ships as — use a vertical socket in the base
with a thin flexible wall. The two are not interchangeable: the magnets end up
90° apart.

## The socket

| property | value | how measured |
|---|---|---|
| plan shape | slot with a half-round end | section outline, 109-pt path |
| width along the edge | **6.00** | section at z = 3 |
| depth into the tile | **6.00** = 3.00 straight + 3.00 half-round (r = 3.00) | section at z = 3 |
| area in plan | **32.14 mm²** | 4 sockets remove 128.56 mm²; `6×3 + π·3²/2 = 32.14` ✓ |
| wall to the tile face | **1.00** (the flex wall) | socket bbox starts 1.00 inside the face |
| open at | **top face** | full 6 × 6 void present at z = 5.5 |
| socket floor | **z = 1.00** | at z = 0.5 only the window remains |
| push-out window | **1.80 wide × 3.90 long**, at the face end, through the socket floor | section at z = 0.5 |
| pitch along an edge | **one per 25.4** (one per inch segment), centred | socket centres at 12.7, 38.1, 63.4, 88.9 … |
| count | **4 per tile inch of perimeter** | 1x1 → 4, 2x2 → 8, 4x4 → 16, 6x6 → 24 |

The 1.00 mm wall is the whole mechanism: it flexes, so a magnet in this tile can
press against the magnet in the neighbour. The 1.80 × 3.90 push-out window frees
that tongue from the socket floor (and lets a stuck magnet be pushed out from
underneath).

## The base

| property | value |
|---|---|
| height | **6.01** (nominal 6.0) |
| 1x1 | solid slab, 4 sockets |
| 2x2 and larger | perimeter band **13.7** wide (carries the sockets) around a through-hole: 2x2 → **23.4 × 23.4** |
| underside | flat, bed-contact; no feet |

## The two-part rule

An OpenForge tile is **not a single print**:

1. the **base** — this 6 mm connector frame, carrying every socket;
2. the **surface** — floor texture or wall body, glued to the base with CA.

Sockets are open at the base's top face, so the surface is what closes them. The
magnet goes in before the surface is glued on.

Consequence the project must respect: **a wall cannot carry a socket.** Its
socket lives in the base underneath it. Any piece taller than 6 mm is a surface
part and must be paired with a base.

## What is ours, not theirs

The surface thickness is **not** measurable from the files we have (only bases
ship in this set). The project uses `SURFACE_H = 2.0`, chosen so a 0.8 mm mortar
groove still leaves 1.2 mm of material (R1.1). If someone measures a reference
floor part, change that one number and nothing else.

## Naming: `base_*` vs `template_*`

The two halves of a tile are named so the viewer tells you which is which:

| prefix | what it is | example |
|---|---|---|
| `base_*` | the 6 mm **connector frame** — every socket and the dovetail live here | `base_floor`, `base_swall_2x1` |
| `template_*` | the plain **surface** that drops onto a base; has no connector of its own | `template_floor_2x2`, `template_wall_2x1` |

`web/bases.glb` is the connector catalogue (our bases + the imported OpenForge
set lives in `web/openforge.glb`). `web/templates.glb` is the plain tops.
Styled variants (brick, wood, dwarven, nature) are made by **decorating a
template**, never by adding a connector to a top.

## Compatibility checklist

- [x] 25.4 mm grid; 50.8 mm 2x2 footprint
- [x] 6 mm base
- [x] socket 6.00 wide × 6.00 deep, 1.00 flex wall, open at the top
- [x] one socket per inch of edge, centred on each inch segment
- [x] push-out window 1.80 × 3.90
- [ ] surface thickness (TBD from a reference floor part)
- [ ] clip systems (OpenLock / DragonLock) — not adopted; magnetic only
