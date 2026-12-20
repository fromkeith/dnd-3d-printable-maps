# OpenForge 2.0 "magnetic+flex" base — measured spec

> **SPEC v2 — FROZEN (2026-12-19).** Changing any number below is a spec bump,
> not an implementation detail. `src/checks.py` records every frozen value in
> `SPEC_FROZEN["v2"]` and fails the build if `src/params.py` drifts from it; the
> only way through is to bump `SPEC_VERSION` and record the new standard.
>
> **v2 change:** the old slide-on dovetail is retired and removed (no `DT_*`
> parameters, no dovetail base). The wall-side connector is now the single
> **glued drop-on joint** located by two shallow round bosses on
> `base_swall_<n>x1` and two matching blind pockets in every wall foot. The
> OpenForge socket, base, tile and wall envelope numbers are unchanged.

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

## Printer floor: Bambu Lab A1 mini, 0.4 mm nozzle

Every tile, wall and relief in this project is authored for the **Bambu Lab A1
mini with its stock 0.4 mm nozzle** (180 x 180 x 180 mm bed, reference slice
0.20 mm layers). That nozzle sets what detail can actually be seen in a print:

- **Minimum surviving feature 0.6 mm** (R1.1; thinner grooves, ribs and gaps are
  averaged away or filled by the slicer), structural walls **>= 0.8 mm**.
- Relief intended to read needs **>= 0.6 mm width** and a step of at least one
  layer (~0.20 mm); the floor-grid legibility gate uses **0.30 mm** relief
  (`GRID_RELIEF_MIN`, R7.15) as the shallow visible step.
- **Texture grooves/patterns** are stronger still: author flat-floored grooves
  **>= 0.8 mm wide and >= 0.4 mm deep** (two 0.20 mm layers) on a heightfield
  of at least **0.20 mm cells**, with noise-warped/worn patterns. Shallow
  (< 0.2 mm) smooth humps are colour-only and disappear in the print - see
  `docs/ART-FLOW.md` and the `nature2` printer pass.
- Do not author detail strips narrower than 0.6 mm for the 0.4 mm nozzle;
  named clearances and minimum walls live in `src/params.py`.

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
ship in this set), and it is **not a fixed spec**. `SURFACE_H = 5.0` is the
project default: thick enough that a 0.8 mm mortar groove leaves 4.2 mm under it
(R1.1), which is what the styled floors need. For the record:

- **height is a range, not a requirement.** Each surface declares its own height
  as a named param (`FLOOR_GRATE_H = 4.0` for a sunken drain, `FLOOR_CARPET_H =
  3.7` for a rug, `FLOOR_PLAIN_H = 5.0` for the walkable reference).
- raised floors (dais, platform) go **above** the default; sunken floors go
  below it, and may sit down inside the base's well. A raised floor is still a
  base + surface pair: the surface foot is on the base top (it closes the
  sockets, so the magnets still go in first) and its **declared rise is measured
  from `TILE_TOTAL`**, the finished floor plane — a platform or dais top lands
  12.7 mm above a neighbouring floor, at 23.7.
- the gate checks each surface against **its own declared height**, not against
  a single number. Wall tops follow the tallest floor in the set.

## Naming: `base_*` vs `template_*`

The two halves of a tile are named so the viewer tells you which is which:

| prefix | what it is | example |
|---|---|---|
| `base_*` | the 6 mm **connector frame** — every socket (and the wall locating bosses) lives here | `base_floor`, `base_swall_2x1` |
| `template_*` | the plain **surface** that drops onto a base; has no connector of its own | `template_floor_2x2`, `template_wall_2x1` |

`web/generic.glb` is the connector catalogue: our floor bases (a raised dais or
platform is a floor replacement and rides `base_floor`), the curved platform
corner, the wall-side `base_swall_*` frames, **and** the imported OpenForge
reference bases for the sizes we do not generate. `web/template.glb` is the plain
tops and wall surfaces (`template_wall_*`; the former `swall_*` duplicate is
retired). Styled variants (brick, wood, dwarven, nature) are made by **decorating
a template**, never by adding a connector to a top.

Each connector size appears **once**. Where an imported piece is contract-identical
to a frame we generate (same socket centres/count and envelope, within
`build_openforge.SOCKET_MATCH_MM` / `EXTENT_MATCH_MM`), the generated frame is
listed and the imported twin is not — the frame is what a surface pairs with.
`sets/generic/README.md` states the match per connector in a generated
*contract-identical to* column; `src/build.py` fails if the table and the live
comparison disagree, or if the catalogue lists a twin or drops an imported piece
with no generated counterpart. The imported bases with no generated counterpart
are listed as imported rows, unmodified (attribution in [`NOTICE.md`](../NOTICE.md)).

### How a floor top is retained (decided)

Measured split of the imported bases: `1x1`, `1x2`, `2x1`, `3x1`, `4x1`,
`1x3`, `1x4` are **solid**; `2x2` and larger are **hollow** with a 13.7 mm
band around a square well (2x2 → 23.4, 4x4 → 74.2, 6x6 → 124.8).

- **2x2 and larger:** the top drops **into the well** — four-sided location, no
  sliding, no rocking. It carries a 2 mm skirt into the well and a rim that rests
  on the 13.7 mm frame; the rim is 0.15 mm/side inside the base footprint so two
  tiles never fight at the seam while the glue sets.
- **1-wide pieces (solid, no well): flat top, glued.** Glue is enough at that
  size; no recess is worth cutting.

Assembled heights, as built: base 6.0 + surface (5.0 default) = **11.0**, wall
tops **36.4**. A reference OpenForge floor tile assembles nearer 7-8 mm, so this
set sits taller on purpose — the extra depth is where the relief lives.

### Wall joint (SPEC v2 standard - every wall surface)

**Every wall in the project uses this one join.** The wall base
`base_swall_<n>x1` is the only wall connector; all wall parts are surfaces on
it: `template_wall_*`, every styled `wall_*`, the door jambs, window, vault
frame, hearth, and the nature2 barriers. `geo.wall_locate_pockets()` is the
one cutter every surface passes through, so no wall can fork the joint.
No dovetail wall base (`base_wall*`, `base_corner`, `base_fireplace`,
`base_door_*`, `base_window_square`, `base_vault_frame`) is built, registered or
exported.

The wall base is the same 12.7 mm half-inch slab with flex sockets on the
floor-facing edge only. There is **no dovetail, undercut, slide or tunnel**:

| property | value |
|---|---|
| base | solid 6.0 mm × 12.7 mm deep, sockets on the floor edge only |
| locating bosses | two round bosses, **Ø3.0 × 1.0 mm high**, on the base top at **y = +3.4 mm** (toward the wall face, clear of the socket band), X = **±(L/2 − 5.0 mm)** |
| wall foot pockets | two blind round divots, **Ø3.4 × 1.2 mm deep**, cut up from the foot's bottom face at the same X/Y |
| clearance | **0.2 mm per side radial** and **0.2 mm vertical** (pocket depth = boss height + 0.2, so the wall seats flush on the base top and the boss never bottoms) |
| retention | CA glue on the base top (the wall covers the whole 12.7 mm top face and traps the magnets); the two bosses + pockets align X, Y and rotation while the glue cures |

Both halves print support-free (R1.2): the bosses are straight vertical
extrusions on a bed-flat base, and the pockets are open to the bed on the
wall's foot (a 3.4 mm bridge over a blind divot). No long sliding fit, no
undercut, no trapped groove — the bulk wall-base stack is just the slab plus
two 1 mm bosses.

## Compatibility checklist

- [x] 25.4 mm grid; 50.8 mm 2x2 footprint
- [x] 6 mm base
- [x] socket 6.00 wide × 6.00 deep, 1.00 flex wall, open at the top
- [x] one socket per inch of edge, centred on each inch segment
- [x] push-out window 1.80 × 3.90
- [x] wall joint (SPEC v2): two Ø3.0 × 1.0 mm locating bosses on `base_swall_<n>x1` + two Ø3.4 × 1.2 mm blind pockets in every wall foot (0.2 mm/side + 0.2 mm depth clear); all walls use it
- [ ] surface thickness (TBD from a reference floor part)
- [ ] clip systems (OpenLock / DragonLock) — not adopted; magnetic only
