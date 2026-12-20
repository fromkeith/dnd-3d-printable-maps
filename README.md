# D&D 3D-Printable Maps — an OpenForge-compatible tile system

An interlocking **D&D 3D-printable map tile system**, built as parametric Python
(`trimesh` + `manifold3d` + `shapely`) and printed on an FDM printer (Bambu A1
mini, 0.4 mm nozzle). The tiles mix with an existing **OpenForge 2.0** collection:
same 25.4 mm grid, same flex-socket connector, same wall/door join conventions.

The **first map** built with the system is the **Dwarven Vault** — the `dwarven`
theme set below. The system is designed to carry further maps as new theme sets.

**Browse everything:** open the generated landing page,
[`web/index.html`](web/index.html) — one card per set, with thumbnail, member
count and a direct viewer link. The viewer fetches each set GLB over HTTP, so
serve the folder first; `file://` will not load the models:

```powershell
.venv\Scripts\python.exe src\serve.py
# then http://localhost:8177/                     (set landing page)
#      http://localhost:8177/viewer_glb.html?m=dwarven.glb
```

## The two-part tile

Every tile is **two prints**:

1. a **connector base** — a 6 mm frame carrying the magnet sockets (and, for a
   wall, the two locating bosses);
2. a decorated **surface** — floor texture, wall body, doorway, window, hearth,
   dais, platform, bridge deck, … — glued (or slid) onto the base.

Props are one-piece and carry no connector; the nature2 floor tiles are surfaces
like every other floor. The
connector itself is a **measured spec, not a design choice**: the socket shape,
depth, pitch, flex wall and push-out window are recorded in
**[`docs/OPENFORGE-SPEC.md`](docs/OPENFORGE-SPEC.md)** — that file is the source
of truth and the numbers are deliberately not repeated here. If a number in
`src/params.py` disagrees with it, the spec wins.

## The sets

Parts are grouped by **theme**, not by type: a dwarven door, floor and wall all
belong to `dwarven`. One set owns one GLB (`web/<set>.glb`), one folder
(`sets/<set>/`) holding its part table with screenshots (`README.md` + `img/`),
its **print STLs** (`stl/`) and, where the set has builders of its own, its
**Python** (`src/`), and one bulk preset. Membership is **derived** from the part
registries — there is no hand-kept member list (R8.1), so the table below is a
guide, not the register.

| set | what it is | members | catalogue | view |
|---|---|---|---|---|
| `generic` | the connector catalogue: our generated frames plus the imported OpenForge bases for sizes we do not generate | 26 | [catalogue](sets/generic/README.md) | [view](web/viewer_glb.html?m=generic.glb) |
| `template` | plain surfaces: the starting point for a new styled part | 7 | [catalogue](sets/template/README.md) | [view](web/viewer_glb.html?m=template.glb) |
| `dwarven` | the first map, the **Dwarven Vault**: floors, walls, doors, window, hearth, vault door, dais, platforms, stairs, bridges, props | 49 | [catalogue](sets/dwarven/README.md) | [view](web/viewer_glb.html?m=dwarven.glb) |
| `nature2` | art-first woodland set: leaf litter, bedrock, woven turf, cracked earth, daisy meadow, open water (waves), corner pond, riverbank floors + boulder, log and thicket wall surfaces | 11 | [catalogue](sets/nature2/README.md) | [view](web/viewer_glb.html?m=nature2.glb) |

**`web/index.html` is generated at build time and is the authoritative list of
sets** (the build fails if a set GLB is missing from it); `web/sets.json` carries
the same data plus per-member sizes and the bulk mappings. If a set is added or
removed, update this table too. The rules for adding a part or a set are in
[`docs/SETS.md`](docs/SETS.md).

## Build → render → read

All commands run from the repo root. Scratch files go under `tmp/`, never the OS
temp directory.

```powershell
$env:TEMP="C:\code\dnd-map\tmp"; $env:TMP="C:\code\dnd-map\tmp"
$env:PLAYWRIGHT_BROWSERS_PATH="C:\code\dnd-map\.cache\ms-playwright"

# 1. build every part, write web/*.glb + sets/*, run the invariant suite
.venv\Scripts\python.exe src\build.py

# 2. serve web/ (one terminal), then render with the viewer
.venv\Scripts\python.exe src\serve.py
.venv\Scripts\python.exe src\shoot.py assembly.glb check

# set screenshots (isolated per part, downscaled into sets/<set>/img/)
.venv\Scripts\python.exe src\shoot_sets.py
```

`src/shoot.py` writes multi-angle renders (iso, front, side, top, **bottom**,
sections, macro) to `.claude/renders/`; **read the PNGs** — numeric gates pass on
geometry that renders upside down, clipped or empty (R7.1). Shape work that must
*read* as an object also goes through the blind-read loop in
`docs/SHAPE-GUIDE.md`.

## Gates

`src/build.py` exits nonzero if anything regressed; the suite prints
`<n>/<n> invariants hold`. The standing gates:

- **printability and fits** — minimum wall, magnet socket geometry (R1/R2),
  sliding clearances on the full decorated envelope, spec footprint and height
  probed on the **as-built mesh** (R7.12), one connected body per part (R7.13);
- **assembly** — `src/assembly_check.py web/<model>.glb` audits pairwise
  interference and clearance on the assembled GLBs before anything is declared
  done;
- **set completeness** — every derived member must be present in its set GLB,
  its README table, have a screenshot, and (for generated parts) its print STL
  in the set folder; an STL anywhere but its canonical set location fails; the
  landing page must link every set GLB (the gate fails the build otherwise);
- **no silent theme drift** — a new part whose theme cannot be derived fails the
  build instead of landing in the wrong set.

The rule numbers (R1 printability … R8 derived artifacts) are in
[`docs/DESIGN-RULES.md`](docs/DESIGN-RULES.md); the repo-specific gates and
day-to-day loop are in [`AGENTS.md`](AGENTS.md) and
[`docs/INDEX.md`](docs/INDEX.md).

## Printing

`src/bulk.py` packs the existing print STLs into 180 × 180 mm plates (one STL +
3MF per plate, plus a manifest) under `exports/bulk/`. Presets include the
existing `floor-set` / `wall-set` / `prop-set`; the theme-set
mappings (`generic-set`, `template-set`, `dwarven-set`, `nature2-set`) are derived
into `web/sets.json`. Stacking, supports and the
slicer recipe are in [`docs/BULK-PRINT.md`](docs/BULK-PRINT.md).

## Licence and attribution

Our content is **CC BY-NC-SA 4.0**, © 2026 Fromkeith; the imported OpenForge
reference files are by Devon Jones / Masterwork Tools under the same licence.
See [`NOTICE.md`](NOTICE.md) for the attribution, evidence and what is imported,
and [`LICENSE`](LICENSE) for the full legal code.

## Layout at a glance

```
src/        parametric builders, gates, set registry, render tools
            (a set's own module lives at sets/<set>/src/, behind a src/ shim)
sets/<set>/ a set's home: README.md + img/ + stl/ (+ src/ if unique)
web/        generated GLBs, viewers, set landing page, sets.json
docs/       design rules, connector spec, base map, set rules, guides
assets/     imported OpenForge reference STLs
exports/    generated bulk print plates (gitignored)
tmp/        all scratch/render work (gitignored)
```

The full file map and the "how to do X" recipes live in
[`docs/INDEX.md`](docs/INDEX.md).
