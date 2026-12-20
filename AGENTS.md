# AGENTS.md — D&D 3D-Printable Maps (OpenForge-compatible tile system)

> **Start here:** [`docs/INDEX.md`](docs/INDEX.md) is the document index, the
> full file map and the "how to do X" recipes; [`docs/SETS.md`](docs/SETS.md) is
> the theme-set rulebook (how a part is grouped, what a set requires, how to add
> a set). The front door is [`README.md`](README.md).
>
> The first map built on this system is the **Dwarven Vault** (the `dwarven`
> theme set); the project itself is the map tile system, not that one map.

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
   **Art-first sets** (new concept-driven themes/sets/parts) also follow
   **`docs/ART-FLOW.md`**: draw concepts in isometric with a colour-removed clay
   plate and a texture macro study, build geometry **mono-first**, and run
   separate fresh blind reads on clay (form) and painted (surface) renders
   before asking for review. Floors are low-relief fused texture, never standing
   props; walls hide the foot core under a natural bank. The agent owns this
   pre-flight; the human is asked only for direction/taste/scope.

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
   - **Floor grid legibility (R7.15):** every floor tile's top carries a visible
     division at each interior 25.4 mm grid line and at the tile perimeter. The
     as-built gate in `src/checks.py` samples every line and requires it
     `GRID_RELIEF_MIN` (0.30 mm) below the panes either side — a floor that reads
     as one undifferentiated surface fails the build.
   - Add a gate the **same turn** any new sliding/insert/spec interface is added
     (R7.3), then run `src/assembly_check.py` on every `web/*.glb`.

## Base primitives (start here for any new piece)

`src/bases.py` holds the **unstyled functional primitives** — the envelope +
connectors/openings only, no texture: `base_floor`, `base_floor_half` (10 × 5 ft),
`base_floor_small` (5 × 5 ft), `base_floor_4x1`, `base_stair`, the curved
`base_platform_corner_round`, the **separate-wall kit** (`base_swall_1x1..4x1`:
half-inch base with flex sockets + two locating bosses), and the **bridge kit** (a deck is
a floor tile with kerbs, so it is a SURFACE on a standard floor base: `bridge_mid_5` /
`bridge_end_5` ride `base_floor_small`, `bridge_mid_10` / `bridge_end_10` ride
`base_floor_half`; one 5 ft cell per piece, two ends alone = 10 ft). A raised
platform or dais is a floor replacement and rides `base_floor`; the square
`base_platform` / `base_dais` frames were duplicate registrations and are gone.

Walls are **not** bases: every straight wall, doorway, window, the hearth and the
round vault frame is a SURFACE on `base_swall_<n>x1`, and a corner is two straight
walls meeting at 90 degrees (`geo.corner_arms`) — nothing to print for the corner.
The plain wall surfaces are `template_wall_1x1..4x1` (the `swall_*` duplicate is
retired); the `base_swall_*` frames are members of `generic`, the **one connector
catalogue**, which also carries the imported OpenForge bases for sizes we do not
generate (an imported piece is listed only when no generated frame is
contract-identical to it). The one-piece `base_wall*`, `base_corner`,
`base_fireplace`, `base_vault_frame`, `base_door_*` and `base_window_square`
frames are retired (legacy horizontal Ø5 × 3 bore) and must not come back.

Before adding a piece, read **`docs/BASES.md`**. The workflow is: clone the
closest base, add a style/opening pass, keep every magnet/slot/window/firebox
cut intact, register the base in `build.BASES` and its spec/probes in
`checks._check_bases`, then build + gate + render. Base catalog: `web/generic.glb`;
STLs: `sets/generic/stl/`.

## Bulk printing (A1 mini)

`src/bulk.py` packs the existing print STLs into full **180 x 180** A1 mini
plates and writes **one STL + one 3MF per plate** into that part's set folder:
`sets/<set>/bulk/<run>/<item>.stl` (a mixed plate is `<dominant>_mixed`), with
a per-set manifest, README and `web/bulk_<run>_<set>.glb` preview. There is no
root `exports/` for bulk. It never rebuilds geometry and gates each plate
(z=0, inside the bed, no touching parts, expected shell count, R7.13).
Presets: `floor-set`, `wall-set`, `wall-2x1-set`, `prop-set`;
custom runs use `--parts name=count,...`.

Stacking is opt-in: `--stack N` puts up to N copies in each X/Y column (9
floors/layer becomes 18, 27, 36). Four 1 mm **breakaway posts** per column make
the stack one connected, sliceable object (without them a slicer rejects the air
gaps as empty layers). Bases stack at 0.4 mm with supports **off**; floor
surfaces use 0.8 mm and need **normal(auto) supports** (not tree), which scar the
visible top of every copy except the topmost. Two-part surface plates are spaced
**8 mm** apart (the 2 mm rim overhang needs support-base room; 3 mm causes
"G-code paths conflict at layer 2"). Turn skirt/brim/prime tower off and do not
auto-arrange. Auto-orient a surface plate only if it stands the stack on its
7 mm edge (decorated face vertical) — then it needs no supports; a face-down
orientation is wrong. Clean styled wall surfaces (`wall_straight/long/tiny/niche/
crypt/art`) stack 3-4 high at 0.4 mm with supports off; the
wall top is a flat 11.1 mm cap. Plain template walls (`template_wall_*`) are
not bulk-stacked for now — print them individually upright. Wall bases
(`base_swall_*`) stack lying on their long outer edge face with
four corner posts on that long-face join; protruding-face walls stay
one layer. The capacity table, exact slicer recipe, scar trade-off and gate are
in **`docs/BULK-PRINT.md`**.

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

Build an interlocking, 3D-printable **D&D map tile system**, designed to be
**compatible with OpenForge** tiles (same grid, magnet holes, and wall/door join
conventions) so the tiles mix with existing OpenForge sets. The **first map**
built with it is the **Dwarven Vault** (the `dwarven` theme set); further maps
are new theme sets on the same system.

**Printer detail floor:** all tiles and relief are authored for the **Bambu Lab
A1 mini with a 0.4 mm nozzle** (0.20 mm reference layers): details below 0.6 mm
(R1.1) do not survive slicing/printing, and steps shallower than ~0.20 mm read
only as a faint surface change. See `docs/OPENFORGE-SPEC.md`.

## Layout (see the skill's "Project layout")

- `src/` — all Python builders (source of truth: `src/build.py` + PARAMETERS);
  `src/bulk.py` packs print plates (see Bulk printing below);
  `src/sets.py` derives the theme sets, their GLBs/READMEs and the landing page;
  `src/shoot_sets.py` renders the per-part set screenshots. Python that exists
  for one set alone lives in that set's folder (`sets/<set>/src/`) behind a
  two-line `src/` shim (`nature2.py`, `build_templates.py`); shared code stays here.
- `sets/<set>/bulk/<run>/` - generated plate STL/3MF print runs, named after the
  item on the plate (gitignored)
- `sets/<set>/` — the set's **home**: generated `README.md` part table, `img/`
  screenshots, `stl/` print files (one canonical STL per part, routed by
  `src/stlpaths.stlp()`), and `src/` when the set owns unique Python. `stl/misc/`
  is the documented fallback for a name that is not a set member.
- `web/` — set GLBs (`<set>.glb`), demo GLBs, viewers, generated landing page
- `docs/` — INDEX.md, SETS.md, DESIGN-RULES.md, OPENFORGE-SPEC.md, BASES.md,
  BULK-PRINT.md, SHAPE-GUIDE.md, SHAPE-TECHNIQUES.md, ASSEMBLY.md,
  NATURE-RENDERING.md, ART-FLOW.md, AGENT-LOOP.md, VERIFY-NATURE.md,
  `reference/nature/` (verifier palette + photo slots)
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
