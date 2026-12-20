# Art-first flow: concept -> print model

How a themed set goes from a photo board to printable parts with **few human
feedback loops**. The agent owns form, texture, printability and the evidence;
the human is asked only for direction, taste, scope and accepted trade-offs.

This is the art-first overlay on `docs/AGENT-LOOP.md`, `docs/SHAPE-GUIDE.md`
and `docs/DESIGN-RULES.md` (those still govern gates and the blind sub-agent).
The `nature2` set was the proving ground; the feedback from its build is baked
into the rules below.

## 0. Why this exists - the nature2 feedback, turned into rules

| what the human had to say | what the agent should have caught first | rule now |
|---|---|---|
| "use an isometric view" | top-down plates hid height, occlusion and brittle standing forms | **iso + clay concept plates are the first-class concept output**, not an extra |
| "remove the colour and see what 3D texture does" | regions were colour-only; painted read hid flat geometry | **two blind reads:** clay (form) and painted (surface); paint is never a crutch |
| "I see raised spots and depressions, not texture" | heightfield humps are not surface texture | every texture zone gets a named **micro-pattern** (grooves, weave/stitch, crosshatch, stipple, mini-waves, carved medallions) |
| "flowers and grass will be brittle; make them flatter, texture not a prop" | floors had tapering stems, blade fans and cup blossoms | **floors are low-relief, fused surfaces** - no standing stems/blades/flowers; budgets below |
| "add noise to the dirt + grass base" | identical repeating cells read machine-stamped | every procedural pattern is **noise-warped, patchily worn + undulated** |
| walls read as pale rocks on a plank / lollipop trees | plinth visible, vertical faces over-exposed, uniform crowns, no clay check | **walls:** hidden foot core + bank cover, clay-first silhouette check, vary masses/leaf sprays/gnarled stems, calibrate rendered colour |
| repeated wall form fixes before good reads | first pass trusted code instead of checking renders and blind reads | **mono-first build + blind read before presenting**; test as-built extents early |
| one blind score swung between "water", "stumps", "rubble" | one fresh agent is a noisy sample | read **two independent agents** on a new/borderline family; act on recurring confusion, not one metaphor |
| "floors didn't have as much detail/texture — factor in the 0.4 mm nozzle" | texture grooves were 0.1–0.2 mm deep (below 2 layers) and smooth cosine humps printed as soft bumps | **printer-texture rule:** flat-floored grooves **≥ 0.8 mm wide, ≥ 0.4 mm deep**, 0.21 mm grid, top-hat patterns; prove in the clay macro |

The goal is not more process for its own sake: each gate below is one of the
places where a cheap image/read check replaces an expensive round of human
feedback.

## 1. The loop and its gates

```
G0 brief -> G1 concepts (iso + clay + macro) -> G2 concept blind reads
   -> G3 build MONO first -> clay blind read -> G4 paint + gates + painted read
   -> G5 decision-ready pack -> human direction
```

| gate | artifact | pass bar |
|---|---|---|
| G0 brief lock | one line per piece: purpose, family contract, footprint + height budget, print orientation, palette source | no piece enters drawing without a base/contract and a budget |
| G1 concept art | iso (+ top/alt) board, **same concepts in mono clay**, macro surface swatch at print scale | every colour zone has a geometric texture; forms survive the clay plate; all inside the family budget |
| G2 concept blind | `blind-kit` clay + painted reads of the concept images | clay read: correct terrain family, >= 3/5; painted: intended surface, >= 4/5 |
| G3 mono build | built mesh as `_clay_*.glb`, clay iso/macro/front/top | built clay blind read: family correct, >= 3/5 (aim 4+); no unplanned silhouettes/plinths/brittle parts |
| G4 paint + gates | region paint, `build.py`, `assembly_check.py`, painted renders | all invariants pass; painted blind read >= 4/5; rendered colours checked, not just hex; clay read does not regress |
| G5 present | evidence pack (below) + 1-3 specific questions | human never has to diagnose a defect, thinness, colour wash or missing view |

`src/build.py` invariants and `assembly_check.py` are hard gates at G3/G4.
The gates here are **design/communication** gates; they complement, never
replace, R1-R8.

## 2. G0 - brief lock

Before drawing, write the family contract for every piece (in `PROPS.md` or
the set brief):

- **Floor surface** on `base_floor`: walkable plate; grid R7.15; no standing
  props; declared height above base; palette tokens.
- **Wall surface** on `base_swall_<n>x1`: foot at `BASE_H`, top
  `TILE_TOTAL + WALL_H` (36.4), foot `50.8 x 12.7`, two locating pockets, X
  extents `50.8`; decoration may bulge in Y above the foot only.
- **Prop**: stands on the bed or glues to a surface (see `docs/SHAPE-GUIDE.md`);
  blind-read the assembled form, not just parts.

Name the print orientation and the one dominant affordance in a sentence. If
that sentence needs "and" twice, cut or split the piece.

## 3. G1 - concept art in isometric + clay

Draw concepts as **canvases first** (HTML5 canvas -> PNG, cheap iteration; see
`sets/nature2/src/canvas/iso.html` and `render_iso.py` as the template):

- **Isometric is mandatory and primary.** Use a faceted heightfield top with
  real relief (not flat fills), cast shadows, occlusion and consistent scale
  with a known neighbour (tile/25.4 mm cube). Top-down alone is a material
  study, not a form study. A flat painted lawn reads fine from above and then
  becomes a board with sprigs in iso.
- **Render the same concepts with colour removed** (`--clay` / neutral fills).
  If a colour blob or prop role disappears in mono, the concept is not ready.
- **Macro surface swatch** at print scale for every texture floor/wall: name
  the pattern in words (mini grooves, herringbone stitch/weave, quilted clump
  cells, diamond crosshatch, stipple dots, parallel mini-waves, crisscross
  crackle, carved petal grooves) and check it reads in clay.

### Floor surfaces: low-relief texture, never miniatures

Floors carry miniature bases and are walked on. Model the **surface**, not a
diorama:

- **Forbidden as floor cues:** standing grass blades/fans, stems, cup-shaped
  blossoms, separate petals/leaf props, anything a thumb would snap off.
- **Allowed and preferred:** patterns carved into / embossed on a solid
  heightfield: grooves, stitch/weave rows, quilt cells, crosshatch + dimples,
  stipple grit, mini-wave ripples, mud crackle, cut cracks, low (**<= 0.75 mm**)
  medallions and leaf reliefs fused over their whole footprint.
- **Printer-texture rule (0.4 mm nozzle, 0.20 mm layers):** a smooth groove/hump
  shallower than ~0.2 mm reads only as colour. Author texture as **flat-floored,
  sharp-walled top-hat grooves ≥ 0.8 mm wide and ≥ 0.4 mm deep** (2 layers) on a
  heightfield of **≥ 0.21 mm cells** (240² for a 50.8 mm tile); layer flat tops
  and flat groove floors (`_groove`, `_line_dist`, `_cell_xy`), not cosine humps.
  Check it in the clay macro before trusting the painted render.
- **Budget (nature2 printer pass, verified):** declared height above base
  **2.7–3.5 mm** (litter 2.7, bedrock 2.9, grass 2.8, earth 3.5, meadow 3.4);
  plate under deepest hollow **≥ 0.8 mm**; solid feature widths ≥ 0.6 mm
  (grooves aim 0.8–1.2 mm, leaves ≥ 0.8 mm with 0.6 mm midribs, medallion
  petals ≥ 0.6 mm thick with 0.6–0.7 mm carved grooves).
- **Different texture per zone** (leaf patch = quilted cells, moss cushion =
  crosshatch + dimples, soil peek = stipple, base = stitch/weave, etc.).
- **Do not cover a whole tile in one parallel wave field** - it reads as
  water/ripples. Reserve parallel mini-waves for damp hollows; use weave/stitch
  or crosshatch for the general turf/earth base.
- **Noise is part of the pattern:** phase-warp the pattern coordinates with
  periodic broad/medium/fine noise, modulate its depth/wear (some regions
  sharper, some worn), and add a low natural undulation + fine grain. A
  machine-identical repeat is a defect. Reference implementation:
  `_value_noise_xy` / `_fbm_xy` and `_turf_terrain` / `_earth_terrain` in
  `sets/nature2/src/nature2.py`.

### Wall surfaces: natural barriers, not pictures on a slab

- Build a **continuous natural mass** (rock outcrop, log barricade, thicket)
  whose silhouette peaks at 36.4 mm. Vary crown/lobe sizes, lean, and spacing;
  avoid rows of equal lollipops or identical spheres.
- Keep one or two visible **gap windows** with gnarled, forked stems/logs so
  the structure reads; hide straight interior stems inside mid/skirt foliage.
- The stone/earth/foliage **bank must cover the hidden core/plinth**; no clean
  flat board showing at the ends/front. Decorations may bulge in Y above the
  foot (e.g. boulders/bushes), but the foot slice stays 50.8 x 12.7.
- **Clay first** tells you whether the silhouette is boulder vs bush; colour
  can refine material but must not be the only thing distinguishing thicket
  from mossy rock.

### Props

Run `docs/SHAPE-GUIDE.md`: one dominant affordance in the silhouette, chunky
forms >= 0.6 mm, no unsupported horizontal cantilevers, root/base down, and a
blind read of the assembled form.

## 4. G2 - concept blind reads (before any geometry)

- Make a kit with `python src/art_flow.py blind-kit <tag> <img1> <img2> <img3>
  --mode clay` (and one with `--mode painted`) from the concept plates.
- A **fresh sub-agent** sees only the three neutral images and the prompt in
  `blind_prompt.md`; never the part name, theme, spec or rationale.
- Record guess, confidence, score and "what would change your mind" in
  `blind_verdict.md`. For a new or borderline family run **two** independent
  agents; weigh recurring words/misreads, not one odd metaphor.
- Iterate in the cheap concept canvas until the clay and painted reads clear
  their bars, then model. Do not "fix it later in 3D" a concept that fails clay.

## 5. G3 - build mono first

1. Geometry only: one watertight body, gold/contract dimensions, rendering
   in neutral clay. Check the as-built mesh `bounds`/`extents` immediately;
   do not trust parameters (a log that scaled its axis by radius looked like a
   full-width wall in the first render).
2. `python src/art_flow.py clay-glb web/<set>.glb --targets a,b,c` writes
   `web/_clay_<set>.glb`; serve web/ and `shoot.py` isolated clay views
   (iso / macro / front / top). Delete the temp GLB afterwards
   (`web/_clay_*.glb` is gitignored).
3. Run a fresh clay blind read (`blind-kit --mode clay`) on the built mesh.
   If it fails, fix geometry before adding colour.
4. Walls: author decorations in a carved frame, normalise the carved mass top
   to `WALL_TOTAL` **before** clipping/union, clip X to the wall length, and
   union onto the hidden foot core/plinth so the mount
   (`geo.as_wall_surface`) cuts the exact foot and locating pockets. Then cover
   the foot/plinth with bank mounds/clods. Add a gate the same turn any new
   interface is added (`R7.3`).
5. If a region-paint helper paints per vertex, remember coarse meshes
   interpolate colour across big faces: move to a finer mesh, or paint through
   material families/masks, or accept only if the blend reads as natural
   weathering. Never judge region tokens by hex alone - inspect the rendered
   pixels; vertical faces in the viewer brighten strongly (dark wall tokens
   `cliff`, `moss_wall`, `bush`, `bush_dark` were chosen by render, not by
   palette value).

## 6. G4 - paint, gates and the painted read

- Add region tokens to `src/materials.py` only (R8.1); tests/build must pass.
- Run `build.py` (all invariants), `assembly_check.py web/<set>.glb`, and the
  set screenshot pass (`shoot_sets.py --only <set>`).
- Painted blind read (`blind-kit --mode painted`): intended surface/object,
  >= 4/5. If painted reads high but clay is weak, record the gap explicitly;
  do not pretend colour removed is solved.
- Printability check on the built mesh: heights/extents, min feature >= 0.6 mm
  (R1.1), overhang <= 45° / no unsupported petals, one body (R7.13), plate
  thickness, grid relief for floors (R7.15), foot/pocket/seat for walls.

## 7. G5 - the decision-ready evidence pack

Every concept round or built batch ends with these artifacts (paths are the
naming convention, not a suggestion):

- `docs/reference/<set>/concept/<round>_<family>_{board,angles,clay}.png`
  - board: colour canonical renders/plates with captions external to the art;
  - angles: iso / macro / front-or-top per piece;
  - clay: paint iso | clay iso | clay macro per piece (the geometry proof).
- `tmp/verify/<tag>/blind/verdict.md` for **both** clay and painted reads
  (guess, confidence, score, recurring confusion, one next fix).
- Gate numbers: build invariants, assembly_check, dimensions and relief.
- A short decision prompt to the human: at most 3 concrete questions
  (which direction/treatment; whether to accept a named gap; scope next).
  Offer a recommendation and the trade-off, never raw unprocessed defects.

**Do not present when:** a render was not read; the clay plate was skipped;
the blind guess is wrong/absent; gates fail; a plinth/board is showing; a
floor has standing props; or the only differentiation is paint. Those are
agent defects, not brainstorms for the human.

**Ask the human when:** two or more genuinely different art directions both
pass the gates; scope/theme needs a taste call; a known gap is a deliberate
trade-off (e.g. thicket clay read 2-3/5 while painted is 4/5); or a new
palette/setting decision is needed.

## 8. Reusable tools

| need | tool |
|---|---|
| uniform grey GLB for clay renders | `src/art_flow.py clay-glb <glb> --targets ...` -> `web/_clay_<set>.glb` |
| neutral blind kit + prompt + verdict sheet | `src/art_flow.py blind-kit <tag> img1 img2 img3 --mode clay|painted` |
| isolated renders | `src/shoot.py` with `SHOOT_ISOLATE=1`, `SHOOT_TARGET=<part>` |
| set screenshots + contact sheet | `src/shoot_sets.py --only <set>` |
| 3D concept canvas template | `sets/nature2/src/canvas/iso.html` + `render_iso.py` (copy and swap `SPECS`) |
| periodic noise helpers | `_value_noise_xy`, `_fbm_xy` in `sets/nature2/src/nature2.py` |
| examples of evidence boards | `tmp/nature2/built_*_board.py`, `built_*_clay_board.py` (scratch patterns to copy) |

All scratch/renders/kits stay under `tmp/` (hard rule 1).

## 9. Honest limits

- A blind sub-agent is a noisy sample; run two on new/borderline families and
  look for agreement, not a single verdict.
- Painted reads are expected to be higher than clay reads for natural floor
  texture; the clay read is a floor, not a target for colour-coded cheating.
  Log the gap, and if clay must read, simplify to fewer/larger/deeper signature
  features instead of adding finer uniform texture.
- Viewer lighting shifts colour substantially on vertical faces; hex values
  are inputs, rendered pixels are the review.
- Concept canvas art is direction, not a mesh; keep the canvas cheap and
  iterate there before spending boolean/union time.
