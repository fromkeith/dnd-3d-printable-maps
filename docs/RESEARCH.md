# Research: D&D minis + 3D-printed modular maps (OpenForge)

Sources are listed at the bottom.

## D&D miniatures — scale & bases

- **Grid:** 1 inch = 5 feet, so printed battle maps use **1-inch (25.4 mm) squares**.
  That is roughly **1:60 scale** (25.4 mm / 5 ft).
- **"Scale"** (28 mm, 32 mm) is a *height*, measured **foot-to-eye on a 6 ft human**,
  not a base size. 28 mm is the legacy size; **32 mm "heroic"** is today's common
  tabletop size (5–10% taller/chunkier). A 28 mm and a 32 mm figure both fit the
  1-inch grid — just don't mix them in one party if you care about looks.
- **Base sizes are convention, not rules.** D&D defines the *space* a creature
  occupies (5 ft square), never the base diameter. Practical convention at 1 inch :

  | Creature size | Space | Base |
  |---|---|---|
  | Tiny | 2.5×2.5 ft | ~15–20 mm (or none) |
  | Small / Medium | 5×5 ft (1 square) | **25 mm (1 in)** |
  | Large | 10×10 ft (2×2) | 50 mm (2 in) |
  | Huge | 15×15 ft (3×3) | 75 mm (3 in) |
  | Gargantuan | 20×20 ft (4×4) | 100 mm (4 in) |

- **25 mm vs 25.4 mm:** the 0.4 mm difference is a business-card edge across the
  diameter. Both are sold for the same job. Don't mix metric and imperial bases
  within one set. Scaling a 3D model scales its base too.

### Map-tile implications
- Design everything on a **true 1-inch (25.4 mm) grid**. A "2×2" tile is **50.8 ×
  50.8 mm**.
- Minis that will stand on the tiles are 28–32 mm scale on **25 mm round bases**
  (Medium). Leave at least 25.4 mm of clear floor per grid square.

## OpenForge — the system to be compatible with

OpenForge (Devon Jones, `devonjones/OpenForge`) is a modular TTRPG terrain system,
originally **Dwarven Forge-compatible**; OpenForge 2.0 targets **28 mm minis** and
the **1-inch grid**.

### Core conventions
- **Tile footprint:** most common is **2×2 inch**; other sizes are whole-inch
  multiples (no 0.5-inch floor tiles). Older OpenForge / Dwarven Forge sets were
  25 mm-grid; newer sets are 1-inch. Convert 25 mm → 1-inch by scaling **101.6%**.
- **Build style:** floors, walls, and bases are **printed separately and glued
  (CA/super glue)**. Wall systems: WoT (wall-on-tile), SW (separate wall),
  **S2W (separate-to-wall, 2024+ default)**, S.
- **Wall thickness:** **0.5 inch = 12.7 mm**.
- **Base height:** other systems need **6 mm cut off their base** to mate with
  OpenForge bases ⇒ OpenForge base ≈ **6 mm** thick.
- **Connection systems:** DragonLock, **OpenLock** (clip holes at tile *vertices*),
  **Magnetic** (sockets on tile *edges*), and combinations. Default is
  **topless OpenLock flex** (no overhangs ⇒ no supports).
- **"Flex magnetic" base** — the current standard, and the one this project uses.
  Measured from the reference STLs (`docs/OPENFORGE-SPEC.md`): a **vertical 6.00 × 6.00 mm
  socket, open at the top face, one per inch of edge, with a 1.0 mm flex wall to the tile
  face**. It accepts a 5 mm sphere **and** cylinders 5×3, 5×2, 4×3, 4×2 (and 3/16"×1/8").
  The thin wall flexes so two magnets can press together through it.
- **Two-part tiles:** a tile is a **6 mm base** (carries every socket) plus a **surface**
  (floor texture or wall body) glued on. Sockets open upward, so the surface closes them —
  magnets go in before gluing. A wall therefore cannot carry its own socket; its socket
  lives in the base underneath.
- **Separate walls** (this project's choice): a **half-inch (12.7 mm) deep wall base**,
  sockets on the floor-facing edge only, **glued drop-on locating joint** (SPEC v2: two
  Ø3.0 × 1.0 mm bosses on the base drop into Ø3.4 × 1.2 mm blind pockets in the wall foot,
  0.2 mm/side clear) — no dovetail, no slide. Walls are held by the floor they stand
  against and the glue.
- **Materials:** print **clips in PETG** (needs flex); bases/floors in PLA is fine.

### Minimal compatible starter set (our target)
For the "most basic pieces that fit together", model to these numbers:
1. **Floor tile 2×2** — 50.8 × 50.8 mm, 6 mm base, 1-inch grid.
2. **Straight wall** — 2-inch run, 12.7 mm thick, on a 6 mm base.
3. **Corner wall** — same section, 90°.
4. **Door / vault arch** — 2-inch opening in a 12.7 mm wall.
5. Connection: start **magnetic-only** (simplest; 5 mm holes on edges, 3 mm deep)
   or **OpenLock-only** (no magnets). A `magnetic.openlock` variant matches the
   OpenForge default later.

### Compatibility checklist
- [ ] 25.4 mm squares, 50.8 mm 2×2 footprint.
- [ ] 6 mm base height; 12.7 mm wall thickness.
- [ ] Magnet holes on **edges**, 5 mm dia (fit 5×3 / 5×2 cylinders and 5 mm sphere).
- [ ] OpenLock holes at **vertices** if using clips.
- [ ] Print clips in PETG.

## Sources
- LITKO, "D&D Mini Base Sizes Chart (mm & Inches)" — https://litko.net/pages/dnd-base-sizes-guide
- TabletopXtra, "D&D Miniatures Size Guide: 28mm, 32mm and Creature Base Sizes" — https://tabletopxtra.co.uk/blogs/news/dnd-minis-size-chart
- Mini3D Maker, "D&D Miniature Sizes" — https://mini3dmaker.com/dnd-miniature-sizes
- OpenForge tutorials, "The OpenForge 2.0 system" — https://masterworktools.github.io/openforge-tutorials/
- OpenForge sets README (connection glossary, magnets, 25 mm vs 1-inch) — https://github.com/devonjones/openforge-tutorials/blob/master/sets/README.md
- OpenForge repo — https://github.com/devonjones/OpenForge
