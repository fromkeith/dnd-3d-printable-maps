# Docs index, file map, and recipes

The front door is [`../README.md`](../README.md). This page is the map: what each
document is for, what every directory holds, and the recipe for the changes an
agent is most likely to make.

## Documents — read this when…

| doc | what it is | read this when… |
|---|---|---|
| [`DESIGN-RULES.md`](DESIGN-RULES.md) | The mandatory R1–R8 rules (printability, clearances, assembly, fasteners, load paths, bought parts, verification, derived artifacts). | **Before any geometry work.** Cite rule numbers in reviews and commit messages. |
| [`OPENFORGE-SPEC.md`](OPENFORGE-SPEC.md) | The measured OpenForge 2.0 magnetic+flex connector spec, the two-part rule and the naming contract. Source of truth for every connector number. | You touch a magnet socket, base, wall joint or tile footprint; or a number in `params.py` disagrees with it. |
| [`BASES.md`](BASES.md) | The base primitives, which styled part rides which base, and how to clone a base into a new piece. | You add or change a base, a doorway/window/hearth, a bridge or a raised floor. |
| [`SETS.md`](SETS.md) | The theme-set rulebook: derivation, overrides, what a set requires (GLB + README + screenshots + bulk preset), the completeness gate. | You add a part or a whole theme, or the build fails with "no derived theme". |
| [`BULK-PRINT.md`](BULK-PRINT.md) | A1 mini plate packing, stacking, supports and the exact slicer recipe. | You are preparing a print run. |
| [`AGENT-LOOP.md`](AGENT-LOOP.md) | The operational build → render → read → blind-verify loop and the rubric used by the verifier. | You are verifying a change or running the blind-read loop. |
| [`SHAPE-GUIDE.md`](SHAPE-GUIDE.md) | How to make a representational form read as its purpose (silhouette, affordances, blind read). | The part must read as an object (prop, tree, door, statue…). |
| [`ART-FLOW.md`](ART-FLOW.md) | Art-first concept -> model flow: iso + clay concepts, two blind reads (clay form + painted surface), low-relief floor texture and wall budgets, decision-ready evidence pack. | You are drawing/modelling an art-first set or batch, or deciding what to show the human. |
| [`SHAPE-TECHNIQUES.md`](SHAPE-TECHNIQUES.md) | Technique catalogue + results log from the shape lab. | You are picking a modelling technique for a new form. |
| [`NATURE-RENDERING.md`](NATURE-RENDERING.md) | The deep reference for nature look/material/metrics work. | You tune nature materials, relief or verifier metrics. |
| [`VERIFY-NATURE.md`](VERIFY-NATURE.md) | How to run `verify_nature.py` and read its report. | You need the Phase-4 render/metrics/rubric gate. |
| [`RESEARCH.md`](RESEARCH.md) | Background research (mini scales, OpenForge conventions). | You need scale or convention context. |
| [`reference/nature/`](reference/nature/) | Nature palette JSON (source of truth) and photo slots. | You change nature colour families. |
| [`reference/nature2/`](reference/nature2/) | The art-first set: licensed photo board, measured palette, generated concept sheets (incl. the **isometric concept painter**, now the standard for new surface/floor art — `sets/nature2/src/canvas/iso.html`), and `PROPS.md` (art → part spec). | You work on the second nature/woodland set, or on the art-first method itself. |

## File map

### `src/` — the source of truth (parametric Python)

| module | what it does |
|---|---|
| `params.py` | Every dimension and **named clearance** (R8.2). Edit numbers here, not in geometry code. |
| `geo.py` | The dwarven styled builders + shared primitives (`box`, `cyl`, booleans, wall-surface conversion, `corner_arms`, wheel seat). |
| `bases.py` | Unstyled connector primitives (floors, wall bases, the curved platform corner, stair), plus `wall_base_name` / `bridge_base_name` derivations. |
| `build.py` | The registries `PARTS` + `BASES`, the assembly demos, STL export, set writing, and the call into the invariant suite. Entry point. |
| `checks.py` | The standing invariant suite (`run_checks`). Every approved fit/spec/feature is a check here (R7.3). |
| `sets.py` | Theme sets: membership derivation, one GLB + README per set, `web/sets.json`, generated `web/index.html`, completeness gate. |
| `build_templates.py` | Shim: the plain template surfaces + their fit gate live at [`sets/template/src/build_templates.py`](../sets/template/src/build_templates.py) (`web/template.glb` via `sets.py`). |
| `build_openforge.py` | Imports the measured OpenForge STLs, measures socket layouts, gates our compatibility (the pieces are catalogued inside `web/generic.glb` by `sets.py`, never a second catalogue). |
| `bulk.py` | A1 mini plate packer → `sets/<set>/bulk/<run>/<item>.stl` (+ `.3mf`, manifest, README) + `web/bulk_<run>_<set>.glb`. Owned by the bulk session. |
| `materials.py` | Colour families and per-vertex albedo baked into every GLB; writes `web/materials.json`. |
| `stlpaths.py` | Routes a bare STL name to its set's folder — `sets/<set>/stl/<name>.stl` — using the `src/sets.py` derivation; also `webpath()`. Unscoped names fall back to `stl/misc/`. |
| `serve.py` | Per-project static server for `web/` (port derived from the folder name; answers `/__project__`). |
| `shoot.py` | Multi-angle headless renders of a GLB/STL through the viewer (`.claude/renders/`). |
| `shoot_sets.py` | One isolated screenshot per set member + set thumbnails + labelled contact sheets. |
| `art_flow.py` | Art-first helpers: `clay-glb` (neutral clay GLB) and `blind-kit` (neutral blind-read images + prompt). |
| `assembly_check.py` | Pairwise interference / clearance / motion-sweep gate for assembled GLBs. |
| `fitmap.py` | Signed-distance fit map; writes `fit_report.json` that the viewer paints as the fits overlay. |
| `verify_nature.py` | Phase-4 nature verifier: geometry gates + image metrics + rubric + coaching report. |
| `shapes.py`, `shape_lab.py` | Shape lab: parametric forms and the sweep/render/verify runner. |
| `checks_template.py` | A template/reference copy of the invariant suite. |
| `make_palette_board.py` | Renders `docs/reference/nature/palette.json` to a swatch board. |

### Generated / data directories

| path | contents |
|---|---|
| `sets/<set>/` | The set's home: generated `README.md` part table, `img/<part>.png` screenshots and `stl/<part>.stl` print files, plus `src/` when the set owns Python that exists only for it (`sets/nature2/src/nature2.py`, `sets/template/src/build_templates.py`). Committed, so a human can see every file. |
| `stl/misc/` | Fallback only, created on demand: an STL for a name that is not a set member (demo/one-off). The build gate reports its contents as non-canonical. |
| `web/` | Set GLBs (`generic.glb` - the one connector catalogue - `template.glb`, `dwarven.glb`, `nature2.glb`), demo GLBs (`assembly`, `parts`, `floors`, `walls`, `platform`, `bridge`, `crypt`, `wrap`, `single_door`, `tiny_wall`), viewers, generated `index.html` + `sets.json` + `materials.json`, set thumbnails in `web/sets/`. |
| `sets/<set>/bulk/<run>/` | Generated bulk print runs, one folder per set, files named after the item (`<item>.stl` / `<item>.3mf`), gitignored. No root `exports/`. |
| `assets/openforge/` | The 21 measured OpenForge reference STLs (imported, never edited). |
| `tmp/` | **All** scratch work (gitignored): build logs, render kits, contact sheets, probes. Never the OS temp dir. |
| `docs/` | The documents above. |
| `docs/reference/nature2/` | The `nature2` art package: `refs/` (12 licensed photos), `board.jpg`, `palette.json` (photo-sampled), `concept/` (concept sheets), `SOURCES.md`. |

## How to do X

### Add a connector base

1. Build it in `src/bases.py` from `geo` primitives; keep every socket/boss cut
   intact (clone the closest base, do not redraw the connector).
2. Register it in `BASES` in `src/build.py` (it then exports to
   `sets/generic/stl/` and joins the `generic` set automatically).
3. Add its as-built footprint/height and connector probe to `_check_bases()` in
   `src/checks.py` (R7.12).
4. `build.py`, then `shoot_sets.py --only generic` so the new screenshot exists.

### Run an art-first concept -> model batch

Read **`docs/ART-FLOW.md`** first. In short:

1. **G0 brief lock:** purpose sentence, base/family contract, footprint + height
   budget, print orientation, palette source.
2. **G1 concepts:** draw in **isometric** with heightfield relief + shadows; also
   render a **clay/mono plate** and a macro texture study (name each pattern:
   grooves, weave/stitch, crosshatch, stipple, mini-waves, carved medallions).
   Floors are low-relief fused texture, never standing props; every pattern is
   noise-warped/worn.
3. **G2 concept blind reads:** `python src/art_flow.py blind-kit <tag> img1 img2
   img3 --mode clay` (and `--mode painted`); fresh sub-agents, record guesses in
   `tmp/verify/<tag>/blind/blind_verdict.md`; iterate the cheap canvas.
4. **G3 mono-first build:** geometry only; `python src/art_flow.py clay-glb
   web/<set>.glb --targets ...` -> shoot isolated clay views -> clay blind read.
5. **G4 paint + gates:** region tokens in `src/materials.py` only; `build.py`,
   `assembly_check.py`, `shoot_sets.py --only <set>`, painted blind read, rendered
   colour check.
6. **G5 present:** evidence pack (`concept/*_board.png`, `*_angles.png`,
   `*_clay.png`, both `blind_verdict.md`, gate numbers) + at most 3 specific
   taste/scope questions.

### Add a styled part / surface

1. Read `docs/BASES.md` and `docs/DESIGN-RULES.md`.
2. Author it in `src/geo.py` (dwarven) or `sets/nature2/src/nature2.py` (nature2,
   imported through the `src/nature2.py` shim); start from the plain
   template/base for its family and add a style or functional opening.
3. Register it in `PARTS` in `src/build.py`; add its invariants to
   `checks.run_checks()` the same turn (R7.3).
4. `build.py` — the theme is derived automatically; if it cannot be derived the
   build fails. `build.py` also regenerates that set's README row.
5. `shoot_sets.py --only <set>` to add its screenshot; the completeness gate
   then passes.

### Add a gate

Add one `check("<statement>", <bool>, "<measured detail>")` in
`src/checks.py` inside `run_checks()` (or `_check_bases`). Probe the **as-built
mesh** (bbox, section, signed distance), never the parameter you just typed
(R7.9). A new sliding/insert/spec interface gets its gate the same turn (R7.3).

### Add a whole theme set

See the step-by-step in [`SETS.md`](SETS.md#adding-a-whole-new-set): add a
`SET_META` entry + `SET_ORDER` in `src/sets.py`, make sure every new member's
theme derives (or add a documented override), then `build.py` and
`shoot_sets.py`. A set is not done until it also has a bulk preset on the
`bulk.py` side.

### Regenerate a catalogue / the landing page

`src/build.py` does it: it rewrites every `web/<set>.glb`, every
`sets/<set>/README.md`, every `sets/<set>/stl/<part>.stl`, `web/sets.json` and
`web/index.html` from the registries. Never hand-edit those files — the
completeness gate compares them to the registry. Images are regenerated only by
`src/shoot_sets.py` (it needs `serve.py` running).

### Make a print plate

```powershell
.venv\Scripts\python.exe src\bulk.py --preset floor-set --sets 3
.venv\Scripts\python.exe src\bulk.py --parts floor_plain=9,base_floor=9
.venv\Scripts\python.exe src\bulk.py --preset dwarven-set --dry-run
```

Output and slicer recipe: `docs/BULK-PRINT.md`. Theme presets are derived into
`web/sets.json` (`dwarven-set`, …); `bulk.py` consumes its own table, so a new
set needs the bulk owner to adopt the mapping.

### Render and actually look

```powershell
.venv\Scripts\python.exe src\shoot.py assembly.glb check
$env:SHOOT_TARGET="wall_mossy"; $env:SHOOT_ISOLATE="1"
.venv\Scripts\python.exe src\shoot.py walls.glb mossy
```

Read the PNGs (R7.1). For a themed part, the per-set screenshot already isolates
it; the labelled contact sheet is `tmp/sets_shots/<set>_contact.png`.
