# AGENTS.md — Dwarven Vault (OpenForge-compatible 3D-printable map tiles)

## Hard project rules

1. **Temp/scratch files stay in the project, never the OS temp dir.**
   Write every temporary, scratch, cache, render, or intermediate file under
   `C:\code\dnd-map\tmp` (the project `tmp/` folder). Do **not** write to
   `%TEMP%`, `%TMP%`, `$env:TEMP`, `$env:TMP`, `/tmp`, or any system temp directory.
   For shell commands, point temp env vars at the project first:

   ```powershell
   $env:TEMP = "C:\code\dnd-map\tmp"; $env:TMP = "C:\code\dnd-map\tmp"; $env:TMPDIR = "C:\code\dnd-map\tmp"
   ```

2. **Read `docs/DESIGN-RULES.md` before any geometry work and cite the rule
   numbers** (R1 printability, R2 clearances, ... R8 derived artifacts). If this
   copy drifts from `.opencode/skills/3d-print-modeling/references/design-rules-checklist.md`,
   the skill copy wins.

3. **Use the `3d-print-modeling` skill** for all modeling. Geometry is
   parametric Python (`trimesh` + `manifold3d` + `shapely`, or `build123d`).
   Never hand-edit mesh output; edit parameters and rebuild.

4. **The non-negotiable verification loop.** After every geometry change:
   rebuild, render multiple angles (`shoot.py`), downscale, and actually **read
   the PNGs**. Numeric/watertight checks alone are not "done".
   The render verification includes a **blind verifier sub-agent**: hand it only the
   HUD-free kit (`tmp/verify/<tag>/blind/img1..3.png`) and "this is a 3D-printable D&D
   tile". It must **guess what the piece is and what it is for before scoring**. Never
   give it the tag, model/part name, material, theme, spec, report, or author rationale;
   preview colour is **not** a purpose cue. Record and interrogate the guess in
   `blind_verdict.md` (`docs/AGENT-LOOP.md`). A wrong guess is a form-communication
   defect to fix, not a reason to reveal the answer. For nature/organic
   work, run `src/verify_nature.py` (Phase 4) and read
   `tmp/verify/<tag>/report.md`; the operational loop, rubric and validator prompt
   are in `docs/AGENT-LOOP.md`.

5. **Every fit and every spec dimension is a standing gate in `src/checks.py`.**
   `src/build.py` runs `checks.run_checks()` and exits nonzero on any regression.
   The policy (all clearances are named in `src/params.py`, R2.5):
   - **Magnets:** every new base uses the **measured OpenForge 2.0 flex socket** —
     a vertical pocket **6.00 mm wide × 6.00 mm deep**, open at the **top** face,
     **one per inch of edge**, with a **1.0 mm flex wall** to the tile face and a
     1.0 mm floor under it, plus the 1.80 × 3.90 push-out window. It accepts the
     whole family (**5×3, 5×2, 4×3, 4×2 mm** and a 5 mm sphere); the reference
     magnet is **4.0 × 2.0 mm**. The thin wall is the mechanism (it flexes so two
     magnets meet), not a rule violation. Reference and method:
     **`docs/OPENFORGE-SPEC.md`** — that file is the source of truth. The old
     **Ø5.0 × 3.0 horizontal bore** is a *different, non-interchangeable* system;
     it survives only in parts not yet migrated and must not be added.
   - **Sliding/slotting parts** (door leaves, vault wheel, frieze, inserts) keep
     **≥0.1 mm/side** slip clearance measured on the **full decorated envelope**
     (bands, rivets, ring pull, bevels), not the bare body (R2.9). The wide door
     slot is **5.0 mm** for a 3.0 mm leaf + 1.4 mm decoration.
   - **Spec conformance (R7.12):** check the **bed footprint and height** of every
     floor/wall from the as-built mesh — 25.4 mm grid, 50.8 mm tile, 6 mm base,
     12.7 mm wall, 31.4 mm height — not the params you typed.
   - **Connectivity (R7.13):** every part must be **one connected body**
     (`mesh.body_count == 1`); no floating rivets/gems/moss/etc. Embed decorative
     adds ≥0.1–0.3 mm into the parent.
   - Add a gate the **same turn** any new sliding/insert/spec interface is added
     (R7.3), then run `src/assembly_check.py` on every `web/*.glb`.

## Base primitives (start here for any new piece)

`src/bases.py` holds the **unstyled functional primitives** — the envelope +
connectors/openings only, no texture: `base_floor`, `base_floor_half` (10 × 5 ft),
`base_floor_small` (5 × 5 ft), `base_wall`, `base_wall_long`, `base_wall_half`,
`base_wall_end`, `base_corner`, `base_door_double`, `base_door_single`,
`base_window_square`, `base_fireplace`, `base_dais`, `base_stair`, the platform
pair, and the **bridge kit** (a deck is a floor tile with kerbs, so it is a
SURFACE on a standard floor base: `bridge_mid_5` / `bridge_end_5` ride
`base_floor_small`, `bridge_mid_10` / `bridge_end_10` ride `base_floor_half`;
one 5 ft cell per piece, two ends alone = 10 ft).

Before adding a piece, read **`docs/BASES.md`**. The workflow is: clone the
closest base, add a style/opening pass, keep every magnet/slot/window/firebox
cut intact, register the base in `build.BASES` and its spec/probes in
`checks._check_bases`, then build + gate + render. Base catalog: `web/bases.glb`;
STLs: `stl/bases/`.

## Shape/form work (representational props)

Any shape that must **read as something** (teapot, tree, vine, chair, lamp, door,
arch, statue, ...) goes through the **blind-read loop** in `docs/SHAPE-GUIDE.md`:

- one dominant purpose affordance in the silhouette; colour is **not** a cue;
- a fresh blind sub-agent gets only the neutral images + "this is a 3D-printable D&D
  tile" and must **guess the object and purpose before scoring**;
- if the guess is wrong, interrogate ("what would change your mind?") and fix the
  form — never reveal the answer;
- read and print are separate gates; fix the read, then the printability gates.

Lab: `src/shapes.py` + `src/shape_lab.py`. Full technique catalogue, the 10-object
results table and discovery log: `docs/SHAPE-TECHNIQUES.md`.

## Project goal

Build the most basic interlocking, 3D-printable dungeon pieces for a **dwarven
vault**, designed to be **compatible with OpenForge** tiles (same grid, magnet
holes, and wall/door join conventions) so they mix with existing OpenForge sets.

## Layout (see the skill's "Project layout")

- `src/` — all Python builders (source of truth: `src/build.py` + PARAMETERS)
- `stl/<subsystem>/` — generated STLs (routed by `src/stlpaths.py`)
- `web/` — live assembly GLB + viewer
- `docs/` — DESIGN-RULES.md, BASES.md, SHAPE-GUIDE.md, SHAPE-TECHNIQUES.md, ASSEMBLY.md,
  NATURE-RENDERING.md, NATURE-KIT.md, AGENT-LOOP.md, VERIFY-NATURE.md,
  `reference/nature/` (palette + photo slots)
- `tmp/` — **all** scratch/temp work (gitignored)
- `.opencode/skills/3d-print-modeling/` — installed skill

## Environment (already set up)

- **Venv:** `.venv\Scripts\python.exe` (deps from `requirements.txt`).
- **Playwright Chromium** is installed inside the project at `.cache\ms-playwright`;
  set `PLAYWRIGHT_BROWSERS_PATH=C:\code\dnd-map\.cache\ms-playwright` before
  running `shoot.py`.
- `shoot.py` is patched to wait for `load` (not `networkidle`) because the viewer
  polls the model every 2 s on Windows, so `networkidle` never settles.
- **Run the build → render → read loop** from the project root:

  ```powershell
  $env:TEMP="C:\code\dnd-map\tmp"; $env:TMP="C:\code\dnd-map\tmp"
  $env:PLAYWRIGHT_BROWSERS_PATH="C:\code\dnd-map\.cache\ms-playwright"
  .venv\Scripts\python.exe src\build.py
  # terminal 1: .venv\Scripts\python.exe src\serve.py
  # terminal 2: .venv\Scripts\python.exe src\shoot.py assembly.glb chk
  # nature/Phase 4 (runs shoot + metrics + rubric + coaching):
  #   .venv\Scripts\python.exe src\verify_nature.py assembly.glb verify --shoot
  # then downscale the PNGs and actually Read them
  ```

- Research notes: `docs/RESEARCH.md` (D&D mini scales, OpenForge 2.0 conventions).
