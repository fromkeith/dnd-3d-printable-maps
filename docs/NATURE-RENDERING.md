# Rendering Nature for the Map Tile System
### Research + a self-verification system for organic tiles, props and materials

Scope: this is about **natural-looking geometry and natural-looking renders** for an
OpenForge-compatible, 3D-printable dungeon-tile kit. It covers moss, grass, trees, bushes,
leaves, logs, dirt, rocks and lichen, plus a practical loop that lets an AI check its own
work and improve it without fooling itself.

It is written against the current repo (`src/geo.py`, `src/params.py`, `src/build.py`,
`src/checks.py`, `src/shoot.py`, `web/viewer_glb.html`) and the project rules in
`docs/DESIGN-RULES.md` (R1 printability, R2 clearances, R7 verification, R8 source of
truth).

---

## TL;DR — the twelve rules

1. **Natural is a stack of scales, not a model.** Macro form, meso clumps, micro texture.
   Missing any scale reads as "CG" or "melted candle". Micro detail can be shading
   (normal/roughness/AO), not geometry.
2. **Imperfection is the signal.** No perfect spheres, no uniform green, no regular
   spacing, no identical repeats. Break symmetry, vary size 15–20%, rotate fully,
   tilt 2–5°.
3. **Scatter by rules, not `rand()`.** Slope, moisture, crevice, upward-facing, canopy
   and seed-cluster rules. Uniform random scatter is the loudest fake in nature art.
4. **Plant ecology, not a plant list.** 2–3 dominant species + 1–2 accents. Dense
   clusters and clearings. Include death and decay (logs, stumps, dead branches).
5. **Moss is bright, patchy and thick.** It replaces the surface, hides the mortar
   underneath, and is lighter than wet bark—not a dark-green stain.
6. **At 28 mm, less is more.** A 2×2 tile is 50.8 mm. Build chunky, readable clumps;
   do not print a lawn of hairline blades. FDM cannot resolve fur/lace (R1.1).
7. **Design for post-processing.** Recesses for flock, peg holes for removable trees,
   rough dirt patches for pigment wash. Printed nature + real tufts beats printed
   foliage alone.
8. **Two render modes.** VERIFY mode: opaque clay, neutral light, AO, macro + raking
   light + silhouette + false-colour print maps. BEAUTY mode: PBR, earth palette, IBL,
   contact shadows. Never verify in beauty or ghost mode.
9. **Fix the renderer before judging the model.** The current shoot/viewer setup renders
   at 50% transparency, all-neutral materials, and frames the 700 mm grid rather than the
   model. That makes every visual verdict unreliable.
10. **Deterministic gates first, images second, aesthetics last.** Watertight, one
    connected body, min thickness, overhang fraction, bed contact, bbox. Then image
    metrics. Then VLM/human judgement.
11. **The validator must not see the author's reasoning.** Give it the spec and the
    image, not your parameter list or your rationale. A model judging a model is not
    ground truth.
12. **One change per iteration; keep a ledger.** For high-variance choices (seed,
    placement) generate K candidates and rank; for continuous parameters, make one
    measurable change and keep it only if a metric or gate improves.

---

## 1. How this project models today (audit)

### What it does well

- **Parametric source of truth.** `src/geo.py` builds every part in print orientation
  with `trimesh` + `manifold3d`; `src/params.py` holds every dimension with a "why"
  comment (R2.5, R8.2). Nothing is hand-edited after generation.
- **A real verification culture.** `src/checks.py` is a geometry unit-test suite
  (watertight, magnet pockets, door paths, footprints). `shoot.py` renders
  iso/front/side/top/bottom + two section cuts into `.claude/renders/`.
- **Organic-adjacent building blocks already exist:** Voronoi rock plates
  (`floor_rock`, `geo.py:789`), blobby moss (`wall_mossy`, `geo.py:738`), logs and coals
  (`fireplace`, `geo.py:854`), wood planks and iron studs (`wall_wood`, `geo.py:643`),
  treasure mounds and coins (`gold_pile`, `geo.py:1067`).
- **The viewer has the right bones:** Three.js r169, ACES tone mapping, PMREM
  `RoomEnvironment` IBL, key/fill/rim lights, contact-shadow decal, section cut,
  live reload (`web/viewer_glb.html`).

### What currently breaks the visual loop

These are observed in the actual code and the actual PNGs, not guesses.

1. **The GLB colours are thrown away.** `build.py:_color()` writes per-part colours,
   but `viewer_glb.html` creates a new `MeshStandardMaterial` and looks up its own
   `PAL` table (copied from a robot project). None of the dwarven names match, so every
   part falls back to `0x8892A0` neutral grey. See `web/viewer_glb.html:299-321,354-357`.
2. **Renders were 50% transparent.** The HUD opacity slider defaulted to `0.5`
   (`viewer_glb.html:203`), and `shoot.py` did not set it to zero. Every `chk_*` PNG was
   therefore a milky ghost—bad for reading relief, contact and material. (Now defaults
   to solid and shoot forces 0.)
3. **The camera frames the grid, not the model.** `shoot.py:87` uses
   `new T.Box3().setFromObject(window._scene)`, and the scene contains a 700 mm
   `GridHelper` and the contact-shadow plane. The model is framed as a small object in a
   huge box. The viewer already exposes the tight box as `window._modelBox`
   (`viewer_glb.html:367`); shoot should use it.
4. **No macro/close-up view.** The seven views are all whole-scene. Organic quality is
   won or lost at 10–40 mm detail; a whole-tile view cannot show a moss edge or a blade.
5. **"Moss" is ten scaled icospheres + three vine boxes** (`geo.py:751-759`). At low
   tessellation and with no noise/clumping they read as melted wax blobs, not moss.
6. **No surface material variation.** Even with the palette fixed, a flat per-part
   albedo is the strongest "CG plastic" cue. Nature needs albedo variation, roughness
   variation and cavity occlusion.
7. **No printability map in the visual loop.** Overhang and wall-thickness failures are
   invisible in a shaded render. They need false-colour passes or the existing
   `wallcheck.py`/slice gate, not more iso shots.

> **Order of operations:** fix items 1–4 first. They are cheap, and every later
> aesthetic judgement depends on them. Do not spend a day sculpting moss and then judge
> it through a translucent grey render.

---

## 2. Research: what makes nature read as natural

### 2.1 Nature is a layer stack, not a pile of props

A believable landscape is built bottom-up: **terrain form → ground material blend →
water → vegetation → entourage** [1]. Each layer must be believable on its own; skipping
one (flat ground, no undergrowth) is instantly readable as fake. The same is true at
tile scale: a floor tile needs an undulating/eroded base, then dirt/pebble/leaf variation,
then moss in crevices, then 2–5 tufts and one larger accent.

### 2.2 Detail at every scale

Photorealism is largely "detail at all scales plus intentional imperfection" [2].
Real surfaces have macro form, meso structure and micro texture. In CG, the cheap way to
get micro detail is **shading**, not triangles: normal/bump maps, roughness variation,
albedo noise and ambient occlusion [5][7]. This matters doubly for print work, where
geometry below ~0.6 mm disappears (R1.1): the print must be readable as chunky form, and
the *render* can still carry finer surface information than the print.

Practical rule: for each natural asset define three levels explicitly.
- Macro: the silhouette and mass (a bush, a log, a rock).
- Meso: clumps, branches, lobes, edges (readable at 3–10 mm).
- Micro: grain, fuzz, speckle, pores (shading only, or ≤0.3 mm decoration that is
  allowed to be lost in print).

### 2.3 Imperfection and variation

The canonical list [2][3]:
- No straight lines, no perfect spheres, no two leaves identical.
- Break symmetry; bevel every hard edge slightly so it catches light.
- Vary colour and roughness across large surfaces; muddle flat planes.
- Vary instances: **15–20% scale variation**, full 360° rotation, **2–5° tilt**,
  per-instance colour jitter [4].
- Avoid tiling/repetition; the eye detects it very quickly [3][4].
- Use asymmetric, non-uniform density: dense clusters, sparse patches, clearings [4].

### 2.4 Scatter with rules (ecology), not uniform random

Uniform random scatter fails because the brain knows real plants follow conditions [4]:
- No trees on 70° cliff faces; bare rock on steep slopes, moss/lichen allowed.
- Density follows moisture, light and seed source: clusters with falloff, not an even
  sprinkle.
- 2–3 dominant species + 1–2 accents is more believable than 15 species.
- Under a dense canopy, ground cover is sparse; in clearings it is dense.
- Deadwood and decay improve perceived realism [6]: logs, stumps, snapped branches and
  root flare are not optional decoration, they are evidence of time.

The **3×3 rule** from environment art is a good budget: 3 tree types, 3 bush types,
3 low-plant types, then variation in size/season/colour [8]. For this kit, even 2 + 2 + 2
is enough for a convincing vault garden or cavern grove.

### 2.5 Moss, lichen and the "green stain" mistake

A shader post-mortem from a rainforest scene is unusually direct and worth quoting in
spirit [9]:
- Real moss is **a few millimetres of pile**; it *replaces* the bark/stone surface rather
  than tinting it. A green multiply lets the underlying fissure pattern read through,
  which is the giveaway.
- Live moss on a wet trunk is a **bright yellow-green with high albedo**, often brighter
  than the litter/bark around it. The first version—dark forest green at 90%—painted the
  near bole almost black and undid the point of the material.
- It is a **patch**, not a coat: heavy near the ground, on the damp side, in crevices.

For PBR authoring: moss albedo spans chartreuse → olive → brown, with moisture-driven
colour shifts; roughness ~0.7–0.9 dry and ~0.3–0.5 wet; metalness 0; AO subtle
(0.3–0.6 strength), because light penetrates the fibrous mass and full black occlusion
looks flat [10]. The same source warns against baking shadows/highlights into albedo:
albedo is pure diffuse reflectance.

### 2.6 Scale is the most common failure

Digital trees often fail because the leaves are too large and the branching too sparse
[11]. At 28–32 mm, a leaf is ~1–3 mm, a tuft is 3–8 mm across, a trunk is 3–6 mm, and a
bush is 10–25 mm tall. Model to those numbers and include a 25.4 mm reference cube/mini
in verification renders so scale is never ambiguous [12].

### 2.7 FDM vs resin reality check

FDM excels at chunky, texture-heavy terrain (stone, rubble, walls, rocks) and struggles
with fine organic detail (fur, lace, thin branches) [13]. Fine foliage usually belongs in
resin, or in post-processing. The practical hybrid is:
- Print the **volume**: dirt base, rock, log, trunk, bush mass, moss crust.
- Apply the **fibre**: static grass, tufts, flock, pigment wash, wash in crevices [14][15].
- Design the print to **accept** that: shallow flock recesses, rough dirt patches, peg
  holes for removable trees, flat spots for tufts [16].

This is the highest-value insight for a printable kit: do not try to print every blade.
Print the *planter*, not the *plant*.

---

## 3. Geometry strategies for printable nature

All of this is subject to R1: min feature 0.6 mm, structural walls ≥0.8 mm, overhangs
≤45°, flat bed contact, no floating islands, one connected body per printed STL.

### 3.1 The procedural toolkit

| Technique | Use for | Notes |
|---|---|---|
| fBm / value noise / simplex | ground undulation, rock weathering, bark, moss breakup | sum octaves, amplitude ↓, frequency ↑ [17][18] |
| Worley / Voronoi | rock plates, cracked dirt, leaf veining, pebble fields | already used by `floor_rock` |
| Poisson-disk / blue noise | scatter points for tufts, pebbles, leaves | avoids clumps and grid artefacts |
| Metaballs / SDF smooth-min | moss crusts, bush masses, canopies, blobs that fuse | then mesh with marching cubes |
| Marching cubes + voxel remesh | turning fields/blobs into one watertight printable body | `trimesh` + `scikit-image` [19] |
| Taubin / Laplacian smoothing | removing voxel stair-steps after remesh | `trimesh.smoothing` |
| Decimation | reducing triangle count before GLB | quadric; check silhouette after |
| Boolean union/clip | attaching organics to the base/tile | `manifold` engine; inputs must be volumes |

`trimesh` already has the pieces: `trimesh.voxel.ops.matrix_to_marching_cubes`,
`mesh.voxelized(pitch).fill()`, `VoxelGrid.marching_cubes`,
`trimesh.curvature.*`, `trimesh.smoothing.filter_taubin`. `matrix_to_marching_cubes`
and `VoxelGrid.marching_cubes` import `skimage.measure`; add `scikit-image` to
`requirements.txt` when you start organic work. (Alternatively `PyMCubes`, but one
dependency is enough.)

### 3.2 Recipe: moss crust (not blobs)

Goal: a thin, irregular crust that hugs the stone, with a broken edge and a lumpy top.

1. Define a 2D mask on the surface: high near mortar joints, the base of walls, upward
   faces, and where a low-frequency noise field says "damp". Use
   `mask = smoothstep(noise) * crevice * up_facing`.
2. Build a height field `h = 0.6–1.8 mm * mask + 0.3 * fbm` (a few lumpy lobes).
3. Add 6–20 metaball lobes of radius 1–4 mm along the mask ridge, with random squash and
   rotation. Keep them *inside* the mask so the edge breaks up instead of drawing a
   smooth outline.
4. Sample the field on a 0.35–0.5 mm voxel grid (print resolution), mesh with marching
   cubes, smooth (Taubin, 5–10 iterations), and clip to the tile.
5. Union with the base and run the print gates. Thickness under 0.6 mm must be cut away,
   not left as a fragile film.
6. Render it with a macro view before deciding it is good. At whole-tile distance the
   crust should read as a *change in surface*, not a pile of balls.

Why not spheres: spheres have a convex, uniform silhouette and identical shading; moss
has a fractal, broken edge and a matte, porous interior. Metaballs + noise + marching
cubes gives the right family of shapes for the same triangle budget.

### 3.3 Recipe: grass tufts

At 28 mm, a tuft is a **clump**, not a lawn.

- Build 4–9 blades per tuft: tapered swept curves or thin capsules, 0.8–1.2 mm thick at
  the base, 4–9 mm tall, leaning 10–35° in different directions.
- Curve each blade with a slight arc; taper to 0.6–0.8 mm at the tip (not zero).
- Fuse blades at the base into a small root plug (2–4 mm) so the tuft is one volume and
  prints from the base up. Union, do not leave intersecting shells.
- Place tufts in clusters (3–7 within 10 mm), not uniformly. Vary scale ±20% and
  rotation 360°.
- For FDM, 5–15 tufts per 2×2 tile is plenty; for resin, more. If a blade cannot survive
  the 0.6 mm rule, merge it into a broader leaf shape rather than thinning it.

### 3.4 Recipe: bushes and canopy

- Mass = 5–15 overlapping squashed icospheres/capsules + a strong fBm displacement on the
  final mesh. Remesh if the union is messy.
- Silhouette is the whole game: lobes of different sizes, gaps, a flatter underside, a
  few protruding twigs. A perfect sphere reads as a topiary ball.
- Surface: break the surface with 0.6–1.2 mm V-grooves or a noise displacement. Do not
  model individual leaves for FDM; use clumped texture + vertex colour variation.
- For a tree: trunk (swept, tapered, root flare) + 2–4 branches + canopy as a separate
  part that pegs on. Removable canopies are both practical for play and easier to print
  [16].

### 3.5 Recipe: logs and deadwood

- Sweep a tapered capsule/cylinder along a slightly curved path; vary radius along the
  length; add a root flare/collar at the ground contact (the experts specifically call
  this out [6]).
- Cut one end jagged (a boolean with a noisy fracture plane), leave the other end as a
  sawn/rounded cut.
- Bark: 0.7–1.2 mm V-grooves running along the log, irregular, not evenly spaced; a few
  knots (small cones/spheres) and a split.
- Moss on the upper side, lichen patches on the sides; darker wet wood underneath.
- Hollow logs print better if the opening faces up; otherwise split and peg.

### 3.6 Recipe: leaves and litter

- Single leaves: 4–8 mm long, 0.8–1.2 mm thick, slight curl and a raised midrib. At this
  scale a leaf is a *shape*, not a texture. Merge a handful into a litter patch or scatter
  a few on the floor tile.
- Leaf litter field: 20–60 leaves, varied species/size/rotation, clustered under trees
  and in corners; partially sink them into the ground (union with the base) so they do
  not float.
- For FDM, a litter relief (0.8–1.2 mm proud, merged) reads better than separate thin
  leaves; for resin, separate leaves are viable.

### 3.7 Recipe: dirt, pebbles, cracked earth

- Base: the floor tile with a low-amplitude fBm undulation (0.2–0.8 mm), then wear
  recesses and a few sunken footprints/roots.
- Pebbles: 1–3 mm flattened icospheres, 10–30 per tile, in clusters, partially embedded.
- Cracks: Voronoi boundaries or a noisy crack network, 0.6–1.0 mm wide, 0.4–0.8 mm deep;
  use the existing two-level mortar trick (wide shallow bevel + narrow deep groove) so
  they print clean (R1.1, `_floor_flagstones` pattern).
- Dirt patches: recessed 0.3–0.6 mm areas with a rougher micro-noise; these are the
  places to apply pigment wash after printing.

### 3.8 Complexity and printability budget

- Aim <100–150k triangles per GLB tile; <50k per single prop. Marching cubes at 0.4 mm
  over a 50.8 mm tile is ~127³ cells; that is fine, but remesh/smooth/decimate before
  export.
- **One connected component per printed STL.** Use
  `len(mesh.split(only_watertight=False)) == 1` as a hard gate. Loose pebbles/leaves must
  be separate STLs or merged into the base.
- **Overhang fraction** at print orientation: face normals with `nz < -cos(45°)`; weight
  by area. Ideally <2–5%, and every overhang has a support-free path.
- **Bed contact:** flat, ≥ a few cm²; organic bumps must not lift the part onto stilts.
- **Min feature:** reuse `wallcheck.py` (voxel EDT + breach check) rather than inventing
  a new thickness test. For organic pieces, report the 5th-percentile local thickness and
  the minimum neck; a single 0.4 mm moss tip that the slicer will delete is a fail.
- **Slice gate (R7.8):** the slicer catches empty layers, floating first layers and
  support explosions that no mesh check sees. Keep it.

---

## 4. Rendering strategy: two modes, one truth

### 4.1 VERIFY mode (default for the AI loop)

Purpose: reveal geometry, printability, scale and contact. Not beauty.

- **Opaque clay** (single neutral material) or a small diagnostic palette; no
  transparency, no ghost.
- **Neutral studio lighting**: key at ~45°, fill, rim; optional raking key at 10–15° to
  expose relief; soft shadows and a ground plane.
- **Ambient occlusion** (GTAO/SSAO) so crevices read.
- **Views**: whole-tile 3/4, front, side, top, bottom, plus **macro** (10–25 mm field of
  view), **raking**, **silhouette on a light background**, and **false-colour print
  maps** (overhang, thickness, component ID).
- **Scale reference**: a 25.4 mm cube or a 25 mm mini base in frame.
- **Same camera/light for before/after**, so image diffs are meaningful.

### 4.2 BEAUTY mode (for the user / portfolio)

Purpose: sell the natural look. PBR, earth palette, IBL, contact shadows, depth of field.
Do not use it to decide whether a feature works.

### 4.3 Materials: the palette is the model

The single biggest visual upgrade is **variation**, not polygon count.

- **Per-part base palette** keyed by material family: stone, moss, dirt, wood, iron,
  gold, cloth. Replace the robot `PAL`; derive the table from the build's material
  definitions and emit `web/materials.json` so the viewer does not hand-maintain a
  duplicate (R8.1).
- **Vertex-colour variation** baked in Python: `base * (0.85 + 0.30 * fbm(vertex))`,
  plus a vertical dirt gradient (darker low), plus upward-facing moss tint. Export as a
  `color` attribute; set `vertexColors: true` in Three.js.
- **Roughness by material**: moss 0.85–0.95; dirt 0.9; stone 0.7–0.85; wood 0.65–0.8;
  iron 0.35–0.5; gold 0.25–0.35 with metalness 1. Organic = metalness 0.
- **AO**: in the viewer use GTAO/SSAO; if baking, hemisphere-ray AO per vertex, but keep
  it subtle (0.3–0.6 strength) so it does not turn into black grime [10].
- **PBR map discipline** if you add textures: base colour in sRGB; normal/roughness/AO/
  metalness in NoColorSpace; a crack in albedo must line up with normal/height/AO [20].
  Incoherent maps are worse than no maps.

### 4.4 Procedural textures without image assets

You do not need a texture library to get natural variation. Two good options:

1. **Bake in Python.** Generate a 512² or 1024² `DataTexture` (or per-vertex colours)
   from the same fBm/Worley code used for geometry. Save as PNG in `web/` or pack into
   the GLB. This keeps the source of truth parametric and reproducible.
2. **Generate in JS with `CanvasTexture`.** A few octaves of value noise + a colour ramp
   for moss/dirt/stone, used as `map`, `bumpMap`, `roughnessMap`. Set
   `wrapS/wrapT = RepeatWrapping`, `colorSpace = SRGBColorSpace` for albedo and
   `NoColorSpace` for data maps [20][21].

For a stone/moss wall, **triplanar projection** avoids UV seams and stretching: sample
the texture three times by world-space X/Y/Z and blend by the normal. In Three.js this is
an `onBeforeCompile` patch around `map_fragment`; it is ~30 lines and removes the need to
UV-unwrap procedural meshes. If that is too much, per-vertex colour + AO already gets
most of the way.

### 4.5 Lighting, camera and background

- **IBL**: `RoomEnvironment` + PMREM is a good start, but it is a *studio*. For nature,
  lower the environment intensity and add a warm low key + cool sky fill + rim.
- **Shadows**: enable `renderer.shadowMap`, `key.castShadow`, mesh cast/receive; keep
  the fake radial contact shadow as a supplement, not a replacement.
- **Background**: dark graphite is good for CAD, bad for silhouettes and natural colour.
  Use a mid-grey or muted green-grey for VERIFY, and a soft gradient/sky for BEAUTY.
- **Camera**: 3/4 hero at 25–35° elevation; macro at 10–20° for texture; top-down for
  layout; low angle for silhouette. Include a known-size reference.
- **Post**: ACES + sensible exposure (do not clip to white); optional depth of field in
  BEAUTY only; subtle vignette is fine in BEAUTY, never in VERIFY.
- **Do not** use pure white or pure black albedo, and do not over-light so the form
  flattens. Raking light is the fastest way to see whether the relief actually exists.

### 4.6 Renderer fixes specific to this repo

1. **Use `window._modelBox`** for framing in `shoot.py`; the current `_scene` bbox
   includes the 700 mm grid.
2. **Force opacity 0** in `shoot.py` (`opacity.value=0; dispatch input`) or add a
   `?solid=1` viewer flag. Verification renders must be opaque.
3. **Fix the palette** and consume the GLB's vertex colours; do not overwrite them with
   the robot `PAL`.
4. **Add nature view presets** to `shoot.py`: `macro`, `rake`, `silhouette`, `top`,
   `bottom`, and two false-colour passes.
5. **Add GTAO/SSAO** and real shadows; the fake contact decal alone is not enough for
   crevices.
6. **Generate a contact sheet** (downscaled) per run so all angles can be read together.

---

## 5. Self-verification and coaching

### 5.1 The loop

```
SPEC (text + reference image)
  → BUILD (params)
  → RENDER SET (opaque, multi-angle, macro, diagnostic)
  → DETERMINISTIC GATES (geometry + print)
  → IMAGE METRICS (silhouette, variation, palette, repetition)
  → VISUAL CRITIQUE (structured, validator blind to author reasoning)
  → ONE CHANGE or K-CANDIDATE SEARCH
  → LEDGER (what changed, which metric moved)
  → repeat
```

### 5.2 Deterministic gates (must pass before aesthetics)

Extend `src/checks.py` (or add `src/checks_nature.py`) with these. They are cheap and
catch the failures that a pretty render hides.

| Gate | Test | Pass |
|---|---|---|
| Watertight volume | `m.is_watertight and m.is_volume` | hard |
| One body | `len(m.split(only_watertight=False)) == 1` | hard |
| Bbox spec | tile/prop envelope ±0.15 mm | hard |
| Bed contact | flat area at z≈0, no floating first layer | hard |
| Min feature | `wallcheck.py` / EDT 5th percentile ≥0.6 mm | hard |
| Overhang | area fraction with `nz < -cos45°` | ≤5% (or supported) |
| Triangle budget | `<150k` per tile, `<50k` per prop | warn |
| Self-intersection | `m.is_volume` + manifold inputs | hard |
| Slice gate | headless slicer | hard (R7.8) |

### 5.3 Image metrics (cheap, deterministic, no GPU)

Render on a transparent or flat background and compute with PIL/numpy:

- **Silhouette coverage**: fraction of non-background pixels. Too low = sparse; too high
  = blob.
- **Silhouette complexity**: perimeter² / area (or box-counting fractal dimension).
  A perfect circle is low; a good bush is high. Track it, do not target a single number.
- **Edge density**: mean Sobel magnitude or fraction of pixels above a gradient
  threshold. Natural surfaces have meso/micro edges; flat plastic does not.
- **Multi-scale contrast**: Laplacian-pyramid energy per octave. A good natural asset has
  energy at several scales; a blob has only the coarse octave.
- **Colourfulness** (Hasler–Süsstrunk): `sqrt(σ_rg² + σ_yb²) + 0.3*sqrt(μ_rg² + μ_yb²)`.
  Uniform green scores low; natural moss/dirt scores higher.
- **Palette distance**: compare the render's dominant colours (k-means) to the intended
  earth palette in Lab space. Catch "everything is grey" and "moss is neon".
- **Entropy**: Shannon entropy of luminance. Too low = flat; too high = noise.
- **Periodicity**: FFT of the image (or autocorrelation) and look for strong off-centre
  peaks. Strong peaks = visible tiling/repetition.
- **Reference similarity**: if a target render/photo exists, SSIM/MS-SSIM/LPIPS. Use
  them only with an aligned reference; they are not a naturalness score [22][23][24].
- **No-reference quality**: NIQE/BRISQUE as a sanity check, not a design objective [22].

**Do not optimize one metric.** A high edge density can be achieved with noise; a high
colorfulness with neon. Use a *panel* and a rubric.

### 5.4 The rubric (score 0–2 each)

| Dimension | 0 | 1 | 2 |
|---|---|---|---|
| Silhouette / form | blob, sphere, uniform | some lobes | clear macro/meso/micro, broken edges |
| Scale | leaves too big/small; no cue | mostly right | reads at 28 mm with reference |
| Variation | identical repeats, grid | some variation | clustered, varied, no tiling |
| Material truth | flat single colour | some noise | albedo+roughness+AO variation, coherent |
| Lighting/contact | floating, flat, no shadow | some depth | grounded, contact shadow, readable relief |
| Printability | islands, <0.6 mm, >45° | minor risks | all hard gates pass, slice clean |
| Reference match | unrelated | loose | clearly the intended species/material |

Pass: **≥11/14 and no 0 in Printability**. A 0 in Printability means stop and fix
geometry; do not polish the render.

### 5.5 The validator protocol (anti-self-deception)

> **Operational update — blind verifier.** The verifier is now a **fresh sub-agent** that
> sees only the HUD-free images and "this is a 3D-printable D&D tile". It must **guess the
> object and its purpose before scoring**, is never given the spec/goals/tag/part name,
> and must not use preview colour as a purpose cue. See `docs/AGENT-LOOP.md`; where this
> section's prompt implies the verifier knows the intent, the blind-guess rule wins.

Research on visual self-correction is sobering:
- A unified VLM in a generate→critique→refine loop improves outputs, but only with a
  structured critique and a score threshold [25].
- VLM validation questions + four reference views measurably improve CAD code [26].
- Naive VLM iteration can *collapse* (79.6% → 48.7% on a grounding task) when the model
  cannot interpret its own visualisation; training/structure is what fixes it [27].
- For low-dimensional parametric design, **random top-k can match or beat self-refine**
  under a small budget, because the score surface is threshold-like [28].
- A model judging a model is not ground truth; the honest validator measures drift and
  recommends, it does not certify [29].

Therefore:

1. **Freeze the spec before rendering**: 3–6 sentences + 1–2 reference photos + the
   rubric. Write it down; do not let the critique drift into "looks nice".
2. **Validator sees only image + spec.** Not the source, params, or the author's
   rationale. This prevents it from inheriting the author's conviction [29].
3. **Describe before judging.** First bullet: "What is visible: scale cue, materials,
   silhouette, density, repetition, artifacts." Then score.
4. **Evidence per row.** "Moss reads as 10 smooth spheres (see upper-left); no broken
   edge; colour uniform #6f8f3a" beats "moss could be better".
5. **One highest-leverage change.** State the exact parameter and the expected metric
   delta. If a change does not move a gate or metric, revert it.
6. **K-candidate for high-variance choices.** For seed/placement/species mixes, generate
   5–8 variants and rank them with the rubric; do not hill-climb a single seed [28].
7. **Blind A/B.** Render old and new with identical camera/light, shuffle, pick. If no
   preference, keep the simpler/cheaper mesh.
8. **Keep a ledger** (JSON or Markdown): iteration, change, gates, metrics, rubric,
   verdict. The next session reads it before touching geometry.

### 5.6 Copy-paste critique prompt

```text
You are a render validator for a 3D-printable tabletop nature tile.
You see: (1) the spec, (2) one or more renders, (3) the rubric.
You do NOT see the source code, parameters, or the author's rationale.

Step 1 — Observe only. Describe what is visible: scale cue, silhouette, materials,
         clump/density pattern, repetition, contact/shadow, obvious artifacts.
Step 2 — Score each rubric row 0/1/2 with pixel-region evidence. No score without evidence.
Step 3 — List defects as: LOCATION -> DEFECT -> SEVERITY (blocker/major/minor)
         -> LIKELY CAUSE -> ONE FIX.
Step 4 — Name the single highest-leverage change. Predict the metric/gate it should move.
Step 5 — State what would make you reject the next iteration.

Rules:
- Do not reward "more detail" if it creates floaters, <0.6 mm features, or >45° overhangs.
- Do not grade the parameter you changed; grade the as-built render (R7.9).
- If a printability gate fails, stop aesthetic critique and fix that first.
- A single score is not a verdict; use the rubric and the deterministic metrics.
```

### 5.7 Coaching heuristics (what to tell the AI next)

When a render is weak, the highest-leverage fixes are usually in this order:

1. **Is it grounded?** Contact shadow, root flare, tufts attached to the base. Floating
   detail is the most common "fake" tell.
2. **Is the silhouette right?** If it reads as a sphere/blob, add lobes, gaps and a
   broken edge before touching material.
3. **Is the scale right?** Put a 25.4 mm reference in frame. Leaves/trunks are usually
   too big, not too small [11].
4. **Is it repeating?** Look for grid spacing or identical clumps; add scale/rotation/
   colour variation and clustering [4].
5. **Is it one colour?** Add albedo/roughness/AO variation; check the palette in Lab.
6. **Is it too smooth?** Add meso grooves/noise, then micro bump; do not add triangles
   blindly.
7. **Is it printable?** Overhang/thickness/one-body gates; if not, simplify the form
   rather than adding supports.

The order matters: material polish on a floating blob is wasted work.

---

## 6. Concrete roadmap for this repo

**Status: Phases 0-6 are implemented.** The remaining items are optional polish
(a Blender/Cycles hero shot, DOF, a deciduous canopy variant, and supports for the
bush), not missing pipeline stages.

| Phase | Status | Evidence |
|---|---|---|
| 0 loop truthful | done | `shoot.py` 10 views, `viewer_glb.html` vertex colours/GTAO/shadows |
| 1 material truth | done | `src/materials.py`, `web/materials.json`, R8.1 gate; `mossy_p1` 0.60 |
| 2 nature kit | done | `src/nature.py` 9 parts, `web/nature_field.glb`; scene verifier 0.80 |
| 3 organic remesh | done | `scikit-image` marching cubes + metaballs + Taubin + displacement |
| 4 self-verification | done | `src/verify_nature.py`, rubric, coaching, reports, ledger |
| 5 beauty | done | Surface-detail toggle + `SHOOT_BEAUTY=1` |
| 6 hybrid finish | done | tree peg/socket, tuft blind socket, flat tile borders, embedded dirt stones, `docs/NATURE-KIT.md` |

### Phase 0 — make the loop truthful (highest ROI)

1. `src/shoot.py`: frame `window._modelBox`, force opacity 0, add `macro`, `rake`,
   `silhouette`, `top`, `bottom` presets; keep the section cuts.
2. `web/viewer_glb.html`: replace the robot `PAL` with a dwarven palette keyed by
   material family; consume `geometry.attributes.color` and set `vertexColors: true`;
   keep the fallback neutral for unknown names.
3. Add `GTAOPass`/`SSAOPass` and real shadow maps; keep the contact decal.
4. Add a 25.4 mm scale cube or a 25 mm mini base to the verification scene.
5. Emit a downscaled contact sheet per run under `.claude/renders/` (plus
   `small/` per-view copies; do not read 2200 px PNGs inline, the image cap is real).

**Status (implemented):**

- `shoot.py` now forces opacity 0 and hides the HUD, frames `window._modelBox` (not
  the 700 mm grid), and writes 10 views: iso/front/side/top/bottom, two sections,
  macro, rake, silhouette, plus `<tag>_contact.png` and `small/`.
- New knobs: `SHOOT_TARGET=<node>` frames one part, `SHOOT_ISOLATE=1` hides the
  others, `SHOOT_NOSHADOW=1` and `SHOOT_NOAO=1` for diagnosis. Target runs also
  scope the section cut to the target's bbox.
- `viewer_glb.html` now uses a dwarven material palette, consumes the GLB vertex
  colours, adds GTAO, real shadows, a camera headlight, and a 25.4 mm scale cube.
- **Colour-space gotcha found during implementation:** trimesh writes sRGB bytes
  into glTF `COLOR_0`, but glTF expects linear. GLTFLoader exposes `COLOR_0` as a
  normalized Uint8 attribute; `getX()` returns 0..1 and writing converted floats
  back into the Uint8 attribute truncates them to black. The fix is to build a new
  Float32 `color` attribute (done). If stone/moss suddenly render black, check this
  first.
- **Still per-part colour:** `wall_mossy` is one mesh, so it can only be one
  colour. It is now a mossy grey-green stone rather than a green-painted wall.
  Stone + green patches require per-face colours or separate meshes (Phase 1/2).
- **Build is green:** during this work the transient `door_single_*` check failures
  (single-door opening / slot / footprint) were resolved by the concurrent
  single-door changes; `src/build.py` now exits 0 and re-exports all GLBs. The final
  verification render is `.claude/renders/final3_contact.png`.

### Phase 1 — material truth (no geometry risk)

1. Add `src/materials.py` with family base colours, roughness, metalness, and a
   per-vertex variation recipe. Derive `web/materials.json` at build time (R8.1).
2. Bake per-vertex colour = base × (0.85 + 0.30·fbm) × dirt gradient × upward moss tint.
3. Add a `--solid`/`?solid=1` viewer flag; default VERIFY to opaque clay.
4. Re-render the existing set and compare; this alone should remove most of the
   "plastic" look.

**Status (implemented):**

- `src/materials.py` is the single source of truth for families (mossy_stone,
  tree_trunk, floor_moss, floor_maple, moss, gold, metal, mossy_log, wood, cloth,
  floor_gravel, dirt, stone), roughness/metalness, variation, dirt gradient,
  upward moss tint, and the `raise_z` height mask that tints raised floor relief
  (moss cushions, leaves, pebbles) without recolouring the flat stone/soil.
- `build.py` bakes per-vertex sRGB colour (smooth position noise × dirt gradient
  + upward moss tint) and writes `web/materials.json` before the checks.
  `checks.py` gates that the JSON still matches `src/materials.py` (R8.1).
- `web/viewer_glb.html` fetches `materials.json` instead of hand-maintaining a
  palette; it uses the GLB vertex colours for albedo and the JSON for
  roughness/metalness/fallback. The sRGB->linear conversion stays in the viewer.
- `wall_mossy` is now **stone with green moss/lichen on upward surfaces** rather
  than a flat grey-green wall. The targeted verifier went from ratio 0.40 to
  **0.60** (`variation` 1 -> 2, `detail` 0 -> 1) while still correctly flagging
  the blob geometry and periodic courses.
- Per-vertex **roughness** is still a single value per family; a procedural
  roughness/normal map is Phase 5, not Phase 1.

### Phase 2 — nature kit v1 (`src/nature.py`)

Start with the smallest set that exercises every problem:

| Builder | Output | Key params |
|---|---|---|
| `floor_dirt` | standard 2x2 loose-soil tile | heightfield, clods, crumbs, embedded stones, flat border |
| `floor_moss` | standard 2x2 mossy flagstone tile | cushion count/radius, joint rows |
| `floor_maple` | standard 2x2 whole-leaf maple carpet | leaf count/radius, mat height, thickness |
| `floor_gravel` | standard 2x2 soil + pebble tile | pebble count/radius, heightfield |
| `grass_tuft` | 8 flat-blade clump + root plug | blades, height, lean, thickness |
| `bush` | lobe-union mass + displacement | lobes, squash, displacement |
| `log` | tapered, curved, broken end | length, radius, bow, bark grooves |
| `tree_trunk` / `tree_canopy` | trunk + branches + canopy | height, trunk r, canopy tiers |

Rules: every builder returns one watertight volume in print orientation; every
builder gets a `seed`; every generated variant is checked by `checks.py`. The four
floor tiles are the standard 50.8 mm grid pieces; the five 3D pieces are props.

**Status (implemented):** `sets/nature/src/nature.py` (via the `src/nature.py`
shim) builds four **standard floor tiles**
(`floor_dirt`, `floor_moss`, `floor_maple`, `floor_gravel`) plus five props
(`grass_tuft`, `bush`, `log`, `tree_trunk`, `tree_canopy`). The old flat
`moss_patch`, `leaf_litter` and `pebbles` patches were removed: those patterns now
live on the tiles. `build.py` exports every floor and prop STL to the set folder,
`sets/nature/stl/`, plus `web/nature_field.glb` (3x3 mixed field with rotations)
and `web/nature_repeat.glb` (same-tile 2x2 blocks for seam/repeat testing). Both
tile-only scenes pass `assembly_check.py --clearance 0` with no whitelist.

Patterns are periodic by construction: the dirt/gravel heightfields use
integer-frequency waves and wrapped features; the moss cushions, maple leaves
and pebbles are duplicated across tile edges. The dirt tile is not a coloured flat
plate: it has a periodic heightfield, separate clods/crumbs, embedded faceted
stones and a flat 1.5 mm border. It has no tuft pegs, pads or flock pits; the tuft
is a glue-in prop. The moss/maple/gravel tiles use raised geometry, with a height
mask only tinting the raised relief. All four floor tiles have a flat border so
neighbours butt cleanly.

Verifier results after the tile rework:

| Target | Verdict | Ratio | Notes |
|---|---|---|---|
| `nature_tiles` (3x3 mixed) | accept | 0.80 | patterns read; mixed rotations avoid a boring repeat |
| `nature_repeat` (2x2 blocks) | accept | 0.80 | same-tile blocks; seam test |
| `floor_dirt_00` | accept | 0.70 | clods/crumbs/embedded stones/border; square silhouette expected |
| `floor_moss_01` | accept | 0.80 | dense moss cushions in joints and on stone |
| `floor_maple_02` | accept | 0.80 | whole-tile maple leaf carpet; blind read: maple-like leaf-litter tile (9/12) |
| `floor_gravel_10` | accept | 0.70 | soil heightfield + embedded pebbles |
| `tree_trunk` | accept | 1.00 | branches + bark grooves + peg |
| `grass_tuft` | accept | 0.80 | flat blades + root plug + socket |
| `log` | accept | 0.70 | half-log, bark grooves, broken end |
| `bush` | refine | 0.50 | distinct lobes; verifier still wants more edge energy |
| `tree_canopy` | refine | 0.60 | tiered conifer; smooth PBR between tiers |

A single floor tile is a square, so its isolated silhouette score is low by
design; the repeat field and the macro are the acceptance for tiles. The prop
scores are unchanged from the earlier prop-scene runs. Repeated tiles are
targeted by node name (`floor_dirt_00`, `floor_moss_01`, ...).

**Blind verifier (required):** after the rework, a fresh sub-agent received only
the neutral HUD-free images. The maple tile was read as a **maple-like fallen-leaf /
leaf-litter floor tile** (object and purpose correct; 9/12), and the dirt tile as a
**rough natural ground floor tile with embedded stones** (10/12). The guesses, fixes
and interrogation are recorded in
`tmp/verify/t_maple/blind/blind_verdict.md` and
`tmp/verify/t_dirt/blind/blind_verdict.md`. The blind feedback drove the leaf
density/thickness and the stone/border pass.

### Phase 3 — organic remesh pipeline

1. Add `scikit-image` to `requirements.txt`.
2. Implement `field_to_mesh(field, pitch)` with `matrix_to_marching_cubes` + Taubin
   smoothing + clipping + `manifold` union.
3. Use it for moss crusts, bushes, canopies and rock weathering. Invent the field with
   fBm + metaballs + masks.
4. Gate: one body, min thickness, overhang, triangle budget. Decimate before GLB.

**Status (implemented):** `scikit-image` is pinned in `requirements.txt`.
`nature.field_mesh()` (padded marching cubes + winding fix + Taubin smoothing)
and the metaball/fBm helpers remain available for future organic work. The
shipped floor tiles use **periodic 2D heightfields** instead: integer-frequency
waves, wrapped clods/ruts/cracks, a closed heightfield slab unioned into the 6 mm
base. The moss/leaf/gravel patterns are wrapped clump/leaf/pebble geometry. The
bush is a lobe union + two-octave normal displacement; the canopy is a revolved
tier profile + displacement; the tuft is flat prism blades. Triangle budgets are
modest (dirt/gravel ~20k, moss ~8k, leaf ~4k, bush ~3.4k, canopy ~1.7k), so no
decimation pass is needed yet. The overhang/min-thickness proxies are checked in
`verify_nature.py --print`; the bush is the only part above the 5% overhang
warning (outer lobes, ~13%), so it may want tree supports. The direct STL print
gate passes watertight/one-body/thickness for every nature part; the bush is the
only `print_gates_ok=False` (overhang), and `docs/NATURE-KIT.md` calls that out.

### Phase 4 — self-verification harness

1. `src/shoot_nature.py`: VERIFY presets + contact sheet + optional false-colour passes.
2. `src/verify_nature.py`: compute the image metrics and rubric JSON into
   `tmp/verify/report.json`; fail on deterministic gates.
3. `docs/reference/nature/`: 2–4 reference photos per material (moss, dirt, bark,
   grass, leaves, rock). Keep them small and licensed; cite the source.
4. A `docs/AGENT-LOOP.md` (or a section here) with the critique prompt, rubric and
   ledger format.

**Status (implemented):**

- `src/shoot.py` gained `SHOOT_METRICS=1`: three extra renders (`m_iso`, `m_macro`,
  `m_top`) on a flat magenta field, so the verifier can build a reliable foreground
  mask without guessing the studio background.
- `src/verify_nature.py` is the one-command loop: runs shoot when needed, measures
  the as-built mesh, segments the metrics renders, computes coverage/complexity/
  edge/detail/colourfulness/Lab-palette/periodicity, scores a provisional rubric,
  writes `tmp/verify/<tag>/report.{json,md}`, copies the images, and appends
  `tmp/verify/ledger.jsonl`.
- `docs/reference/nature/palette.json` is the material-family source of truth;
  `src/make_palette_board.py` derives `palette.png`; `manifest.json` holds the
  licensed photo slots.
- `docs/AGENT-LOOP.md` is the operational loop, rubric, validator prompt, ledger
  rules, and limitations.
- Verified on `assembly.glb` (accept, ratio 0.90) and the targeted
  `wall_mossy` (refine, ratio 0.60 after Phase 1 — stone + upward moss, still
  flags the blob geometry and periodic wall courses).

### Phase 5 — beauty (optional, after the loop is honest)

- Three.js PBR + procedural textures + DOF for in-browser beauty.
- Or export a hero scene to Blender/Cycles for portfolio shots, but never let the Blender
  result drive the parametric source. The source of truth stays `src/`.

**Status (implemented):** `web/viewer_glb.html` has a **Surface detail (beauty)**
toggle. It injects a world-space value-noise shader (`onBeforeCompile`) that
modulates roughness and albedo on the GLB materials; it is **off by default** so
the verifier measures the actual geometry/material. `SHOOT_BEAUTY=1` turns it on
for a beauty contact sheet:

```powershell
$env:SHOOT_BEAUTY="1"; .venv\Scripts\python.exe src\shoot.py nature_field.glb beauty
```

DOF and a Blender/Cycles hero pass remain optional; the in-browser beauty pass is
the shipped Phase 5 result.

### Phase 6 — hybrid physical finish

Design the print to accept real scenery:
- No flock pits in v1; `floor_dirt` is a clean soil floor with embedded stones.
  Static grass is optional scatter glued into shallow hollows.
- Tree peg/socket; tuft blind socket (glue-in, or a separate planter with a peg).
- Rough, matte patches for pigment wash; smooth stone for drybrush.
- A small hole pattern under moss areas is not needed; moss is better as relief.

This is likely how the set will look most natural on the table, and it is cheaper in
print time than trying to resolve every blade in FDM.

**Status (implemented):**

- `floor_dirt` is loose soil with clods/crumbs, embedded faceted stones and a flat
  1.5 mm border. It has no pegs, pads or flock pits; the tuft is a glue-in prop.
- `grass_tuft` has a Ø2.6 × 1.2 mm blind socket (glue-in, or on a separate
  planter with a 2.4 mm peg).
- `tree_trunk` has a Ø3.0 × 5.0 mm top peg; `tree_canopy` has a Ø3.4 × 5.2 mm
  blind socket (0.2 mm/side clearance) and rests on the trunk top.
- `checks.py` gates socket openness, clearance, flat beds, magnet pockets, the
  1.5 mm border and tile footprints. `docs/NATURE-KIT.md` covers print
  orientation, painting, flocking, and assembly.

---

## 7. Metric thresholds that are useful (starting points, tune with data)

| Metric | Use | Starting interpretation |
|---|---|---|
| Silhouette coverage | emptiness vs blob | 0.15–0.55 of frame for a single tile; depends on crop |
| Silhouette perimeter²/area | edge complexity | track relative to the part's baseline; a sphere is low |
| Edge density | surface detail | non-trivial meso/micro energy; avoid near-zero |
| Multi-scale energy | detail at scales | energy in ≥3 octaves; reject single-octave blobs |
| Colourfulness | palette life | > a flat-colour baseline; do not reward neon |
| Palette ΔE (Lab) | material truth | moss/dirt/stone near their reference clusters |
| Periodicity peak ratio | tiling | no dominant off-centre FFT peak |
| Overhang fraction | printability | ≤5% of area, or explicitly supported |
| Min thickness | printability | ≥0.6 mm (5th percentile), walls ≥0.8 mm |
| Connected components | printability | exactly 1 per STL |
| Triangle count | budget | <150k/tile, <50k/prop |

These are **tripwires**, not goals. A render that passes all of them can still look bad;
that is what the rubric and the eye are for.

---

## 8. Common failure modes (and the fix)

| Symptom | Real cause | Fix |
|---|---|---|
| "Melted wax" moss | low-poly spheres, no mask/noise | metaball crust + fBm + broken edge + macro render |
| "Broccoli" tree | canopy = spheres, leaves too big | lobe clumps + silhouette breakup + scale check |
| "Plastic" stone | flat albedo, no AO, over-lit | vertex variation + GTAO + roughness variation + raking light |
| "Green carpet" grass | uniform scatter, one colour | cluster placement, 15–20% scale variation, 2–3 species |
| "Floating" props | no root flare/contact | embed/union into base; contact shadow; check bottom view |
| "Same tile again" | one seed, grid spacing | seed per tile, blue-noise scatter, vary density |
| "Looks fine in iso" but fails print | no diagnostic views | overhang/thickness maps + slice gate + bottom view |
| "AI says it's good" but isn't | validator saw the rationale / single score | blind validator, rubric, deterministic gates, A/B |

---

## 9. Sources

1. Studio Matrx, *Nature & Landscape Scenes* — the layer stack, scatter variation.
   https://www.studiomatrx.org/students/architectural-visualization-rendering/nature-and-landscape-scenes
2. Befores & Afters, *The Complete Guide to Photorealism* (excerpt) — detail at all
   scales, imperfections, breaking symmetry.
   https://beforesandafters.com/wp-content/uploads/2021/11/TheCompleteGuidetoPhotorealism_excerpt.pdf
3. Skylos, *quick tips for naturalistic CG renders* — bevels, noise, colour variation,
   scale, camera flaws. https://skylosblog.com/posts/blender-realism
4. StraySpark, *Building Believable Biomes: Rule-Based Environment Scatter* — why random
   scatter fails, 15–20% scale variation, rotation/tilt, clustering.
   https://www.strayspark.studio/blog/building-believable-biomes-procedural-scatter
5. Three.js, *Materials* manual — PBR, roughness/metalness, PBR map roles.
   https://threejs.org/manual/pages/materials.html
6. *DeadWood: Including Disturbance and Decay in the Depiction of Digital Nature*,
   ACM TOG 2024 — deadwood improves realism; root flare, moss/lichen/fungus,
   within-species colour variation. https://dl.acm.org/doi/full/10.1145/3641816
7. Three.js Resources, *Materials Guide* — map impact order (albedo > normal >
   roughness > AO > metalness). https://threejsresources.com/guides/materials
8. BSM3D, *Building Natural, Urban and Procedural Worlds in Houdini* — the 3×3 rule,
   masks and scatter. https://www.bsm3d.com/articles/houdini-environments-building-worlds.html
9. Jungle Trail vegetation shader notes — moss replaces bark, is bright, is a patch.
   https://raw.githubusercontent.com/StarKnightt/jungle-trail/f51dd0f1e6bf4541df785478cb435a2d04f9dc36/src/world/vegetation.js
10. AITextured, *Expert Guide to Moss Textures for Realistic PBR Workflows* — albedo
    range, roughness dry/wet, AO strength, no baked light.
    https://aitextured.com/articles/expert-guide-moss-textures-realistic-pbr-workflows.html
11. 80.lv, *Mimicking the Nature with Vue and World Machine* — tree scale, leaf size,
    breaking repetition. https://80.lv/articles/mimicking-the-nature-with-vue-and-world-machine
12. 3DArtist / Michael Tanzillo, *Creating Vast Landscapes in 3D* — scale references,
    vertical variation, gobo light. https://3dartist.substack.com/p/creating-vast-landscapes-in-3d
13. PrintForgeHQ, *3D Printing Tabletop Terrain on FDM* — FDM excels at chunky relief,
    struggles with fine organic detail. https://printforgehq.com/3d-printing-tabletop-terrain-fdm
14. The Printing Goes Ever On, *finishing techniques* — flocking, static grass, pigment
    powders, restraint. https://theprintinggoeseveron.com/how-to-make-3d-printed-terrain-look-better-with-simple-finishing-techniques
15. Tripo3D, *How to Make Tabletop Terrain* — washes, basing/flocking, matte varnish,
    print settings. https://www.tripo3d.ai/blog/how-to-make-tabletop-terrain-3d-print
16. Advanced RPGs, *Modular 3D Printed Terrain* — textured earth first, tufts not
    field-wide fuzz, removable peg trees. https://advancedrpgs.com/modular-3d-printed-terrain-for-tabletop-rpgs
17. MDPI, *A Survey on the Procedural Generation of Virtual Worlds* — fractal noise,
    Voronoi, LOD. https://www.mdpi.com/2414-4088/1/4/27/html
18. AutoBiomes, *procedural generation of multi-biome landscapes* — fractal noise
    limitations, masks, asset placement. https://cgvr.cs.uni-bremen.de/papers/cgi20/AutoBiomes.pdf
19. Marching cubes / metaballs explainer and Blender print reference — implicit surfaces,
    one voxel remesh for organic print models.
    https://github.com/hanbollar/MarchingCubes-Implicit-Surfaces
    https://github.com/elithril/blender-kiln/blob/main/plugin/references/print.md
20. CraftPBR, *AI Game Textures: PBR Workflow* — map coherence, colour space, metalness
    semantics. https://craftpbr.com/guides/ai-game-textures
21. Three.js, *MeshStandardMaterial* docs — map/roughness/metalness/AO/bump slots and
    colour-space requirements. https://threejs.org/docs/pages/MeshStandardMaterial.html
22. MathWorks, *Image Quality Metrics* — SSIM/MS-SSIM, no-reference BRISQUE/NIQE/PIQE.
    https://www.mathworks.com/help/images/image-quality-metrics.html
23. Hugging Face / PrunaAI, *Objective Metrics for Image Generation Assessment* — PSNR,
    SSIM, LPIPS definitions and limits.
    https://huggingface.co/blog/PrunaAI/objective-metrics-for-image-generation-assessment
24. PIQ documentation — full/no-reference metric catalogue.
    https://piq.readthedocs.io/en/latest/overview.html
25. IntroSVG, CVPR 2026 — generate → critique → refine with rendered feedback and a
    score threshold.
    https://openaccess.thecvf.com/content/CVPR2026/papers/Wang_IntroSVG_Learning_from_Rendering_Feedback_for_Text-to-SVG_Generation_via_an_CVPR_2026_paper.pdf
26. CADCodeVerify, ICLR 2025 — VLM validation questions + four reference views improve
    CAD generation. https://proceedings.iclr.cc/paper_files/paper/2025/file/81a934cd364e18ea6fdeaf57a93c17d4-Paper-Conference.pdf
27. *Iterative Visual Thinking*, 2026 — naive VLM self-iteration can collapse; structure
    and training are required. https://arxiv.org/html/2606.13156v1
28. *Is Feedback All You Need?*, IUI 2026 — random top-k can match/beat self-refine for
    low-dimensional parametric design.
    https://dl.acm.org/doi/full/10.1145/3742414.3794725
29. Render Director — model-judging-model caveat; validator blind to the director's
    reasoning; multi-dimensional sub-scores.
    https://github.com/thilo-h/render-director
30. minihellboy/claude-blender, *Visual iteration: the render–critique loop* — draft
    cheap, critique the returned image, finish expensive.
    https://github.com/minihellboy/claude-blender/blob/main/examples/01-visual-iteration.md

---

## Appendix A — useful snippets

### A.1 fBm field (no extra dependency)

```python
import numpy as np
from scipy import ndimage

def _fit(a, shape):
    out = np.zeros(shape, np.float32)
    s = tuple(slice(0, min(a.shape[i], shape[i])) for i in range(len(shape)))
    out[s] = a[s]
    return out

def fbm(shape, octaves=5, base=4, persistence=0.5, seed=0):
    rng = np.random.default_rng(seed)
    acc = np.zeros(shape, np.float32)
    amp = 1.0
    for o in range(octaves):
        g = rng.random((base * 2**o,) * len(shape)).astype(np.float32)
        g = _fit(ndimage.zoom(g, np.array(shape) / np.array(g.shape), order=3), shape)
        acc += amp * g
        amp *= persistence
    acc -= acc.min()
    return acc / max(acc.max(), 1e-6)
```

### A.2 Field → watertight mesh

```python
import trimesh
from trimesh.voxel.ops import matrix_to_marching_cubes   # needs scikit-image

def field_to_mesh(field, pitch, threshold=0.5, smooth=10):
    m = matrix_to_marching_cubes(field > threshold, pitch=pitch)
    if smooth:
        # trimesh alternates +lamb / -nu internally, so nu is a positive magnitude
        trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=0.53, iterations=smooth)
    return m
```

### A.3 Print gates (starter)

```python
def connected_bodies(mesh):
    return len(mesh.split(only_watertight=False))

def overhang_fraction(mesh, limit_deg=45.0):
    nz = mesh.face_normals[:, 2]
    a = mesh.area_faces
    return a[nz < -np.cos(np.radians(limit_deg))].sum() / max(a.sum(), 1e-9)
```

For thickness, reuse the project's `wallcheck.py`; do not invent a second definition.

### A.4 Three.js opaque clay verify material

```js
const mat = new THREE.MeshStandardMaterial({
  color: 0xb8b2a6, roughness: 0.82, metalness: 0.0,
  side: THREE.DoubleSide
});
// after load:
const op = document.getElementById('opacity');
op.value = 0; op.dispatchEvent(new Event('input'));   // kill the 50% ghost
```

### A.5 Viewer framing fix for shoot.py

```js
const box = window._modelBox || new T.Box3().setFromObject(s);
const ctr = box.getCenter(new T.Vector3());
const r   = box.getSize(new T.Vector3()).length() / 2;
```

### A.6 Image metrics (starter)

```python
import numpy as np
from PIL import Image
from scipy.ndimage import sobel

def metrics(path):
    im = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255
    rgb, a = im[..., :3], im[..., 3]
    g = rgb.mean(-1)
    e = np.hypot(sobel(g, 0), sobel(g, 1))
    rg, yb = rgb[..., 0] - rgb[..., 1], 0.5 * (rgb[..., 0] + rgb[..., 1]) - rgb[..., 2]
    colorfulness = (np.sqrt(rg.std()**2 + yb.std()**2)
                    + 0.3 * np.sqrt(rg.mean()**2 + yb.mean()**2))
    hist = np.histogram(g, bins=64, range=(0, 1))[0].astype(float)
    p = hist / max(hist.sum(), 1.0)
    return {
        "coverage": float((a > 0.05).mean()),
        "edge_density": float((e > 0.10).mean()),
        "colorfulness": float(colorfulness),
        "luma_entropy": float(-(p[p > 0] * np.log2(p[p > 0])).sum()),
    }
```

Add multi-scale Laplacian energy, Lab palette distance and an FFT periodicity peak if
you want the full panel. Treat them as tripwires, not objectives.

### A.7 Rubric JSON shape

```json
{
  "iteration": 3,
  "spec": "moss on a cracked floor tile, 2x2, chunky, no floating",
  "scores": {
    "silhouette": 1, "scale": 2, "variation": 1,
    "material": 1, "lighting": 2, "printability": 2, "reference": 1
  },
  "defects": [
    {"where": "upper-left crust", "what": "reads as 3 spheres",
     "severity": "major", "cause": "lobe radius too large / no edge noise",
     "fix": "halve lobe radius, add fbm edge mask"}
  ],
  "change": "lobe_r 4.0 -> 2.2, edge_noise 0.0 -> 0.35",
  "expected": "silhouette complexity up, edge_density up",
  "verdict": "refine"
}
```

---

## Appendix B — one-page "is this natural yet?" card

- Does it have a **macro form** I can name from 300 mm away?
- Does it have **meso clumps** at 3–10 mm, and **micro texture** in the shading?
- Is there a **known-size reference** in the frame? Are the leaves/trunks the right size?
- Is it **grounded** (contact shadow, root flare, attached tufts)?
- Is the **silhouette broken/irregular**, or a circle/sphere?
- Is there **variation** in size, rotation, colour, density, and no visible grid?
- Is the **moss patchy and bright**, or a dark green coat?
- Are the **materials coherent** (albedo/roughness/AO agree; no baked shadows)?
- Does it pass **one body / min thickness / overhang / bed contact / slice**?
- Would the **validator reject** it on the rubric, with evidence? Write that evidence
  before you decide to keep it.
