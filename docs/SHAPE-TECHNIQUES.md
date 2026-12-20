# Shape techniques for our trimesh / manifold3d stack

Investigation branch: `lab/shapes` (worktree `C:\code\dnd-map-lab\dnd-map`).
This is the field guide for generating *forms* (not just tiles) in our toolchain:
`trimesh` + `manifold3d` + `shapely` (+ numpy/scipy). `build123d` is **not** installed
in this venv, so no BREP fillets/lofts; we build forms from profiles, revolves, sweeps,
hulls, unions and a small amount of voxel/smoothing work.

Every snippet below was run against the installed trimesh (5.2.2) and checked for
watertightness. Re-run the gates after every change: `bed footprint`, `watertight`,
`body_count == 1`, then the verifier loop.

## 0. Non-negotiables (from docs/DESIGN-RULES.md)

- Every mesh handed to a boolean must be a **watertight volume** (`is_volume`); manifold
  throws "Not all meshes are volumes!" otherwise.
- Min printable feature **0.6 mm**; structural walls ≥0.8; overhangs **≤45°**.
- One connected body; embed decorative adds ≥0.1–0.3 mm (R7.13).
- Declare the print orientation before modeling (R1.3). Build in print orientation so the
  verifier's `--print` gates are trustworthy.
- Magnets/slots: holes = nominal + clearance (R1.12).
- `docs/DESIGN-RULES.md` is the authority; cite rule numbers.

## 1. What the library actually gives us (verified)

| call | use | notes |
|---|---|---|
| `trimesh.creation.box(extents)` | blocks, panels, legs | centered on origin |
| `trimesh.creation.cylinder(radius, height, sections)` | posts, stems, discs | axis Z, centered |
| `trimesh.creation.cone(radius, height, sections)` | horns, tapers | **base at z=0, apex at +height** (not centered) |
| `trimesh.creation.icosphere(subdivisions, radius)` | organic blobs, boulders, leaves | smooth-ish sphere |
| `trimesh.creation.uv_sphere(radius, count)` | rounder spheres | denser |
| `trimesh.creation.capsule(height, radius)` | limbs, rounded bars | axis Z |
| `trimesh.creation.annulus(r_min, r_max, height)` | rings, hoops, wheel rims | hollow tube |
| `trimesh.creation.torus(major, minor, segments)` | handles, hoop rings | lies in XY, axis Z |
| `trimesh.creation.extrude_polygon(Polygon, height)` | any flat profile → prism | profile in XY, extrudes +Z |
| `trimesh.creation.revolve(linestring, sections, cap)` | lathe: teapot, vase, lamp, leg | linestring = **(radius, z)**; revolves about Z |
| `trimesh.creation.sweep_polygon(Polygon, path, cap=True)` | tubes/vines/spouts/branches | path = (N,3); cap both ends |
| `trimesh.convex.convex_hull(points)` | lofts, tapers, bevels | hull of bottom+top loops |
| `trimesh.boolean.union/difference/intersection(engine="manifold")` | CSG | inputs must be volumes |
| `trimesh.smoothing.filter_taubin/filter_humphrey` | soften organic unions | can shrink; re-check watertight |
| `trimesh.voxel.ops.multibox`, `matrix_to_marching_cubes` | remesh a union of blobs | tuning pitch is the cost |
| `trimesh.repair.fix_normals/fill_holes` | rescue | do not rely on it for design errors |

## 2. Technique catalogue

### 2.1 CSG (the workhorse)

```python
from trimesh.boolean import union, difference, intersection
body = union([a, b], engine="manifold")
body = difference([body, cutter], engine="manifold")
```

- Union **overlapping** volumes; coplanar-only contact can leave separate bodies (the
  floating-geometry gate catches it). Overlap decorative adds 0.1–0.3 mm into the parent.
- Difference cutters should over-travel past the face (~1 mm) for a clean opening.
- Booleans are the slow part; batch cutters into one union before one difference.

### 2.2 Flat profiles + extrusion (panels, doors, arches, leaves)

```python
from shapely.geometry import Polygon, Point
profile = Polygon([(0, 0), (30, 0), (30, 20), (0, 20)])
panel = trimesh.creation.extrude_polygon(profile, height=3)   # XY profile -> +Z thickness
```

- `Polygon.buffer(r)` rounds/offsets a profile (rounded-rectangle seats, leaf shapes,
  serrated edges via buffer + boolean).
- Build the profile in the **bed plane** and extrude the thickness → prints flat, no
  overhangs. This is the safest orientation for doors, arch panels, wall art.
- A through-hole in the profile (e.g. arch opening) is just a Polygon with an interior
  ring or a `difference` of two polygons **before** extrusion.

### 2.3 Revolve / lathe (teapot, vase, lamp, pedestal)

```python
# (radius, z) profile, left edge must be on the axis (radius 0) for a closed solid
prof = [(0, 0), (14, 0), (16, 4), (12, 12), (6, 14), (6, 17), (0, 17)]
body = trimesh.creation.revolve(prof, sections=64, cap=True)
```

- Verified: profile spans radius 0→16, z 0→17 → a 32 mm diameter, 17 mm tall solid.
- Put the profile points in order; return to radius 0 at both ends (a closed cross-section).
- `sections=48–72` for round forms; lower for faceted/dwarven.
- Combine with a lid (small revolve) + knob (sphere), a spout and a handle.

### 2.4 Sweep along a path (spouts, vines, branches, handles, chair rails)

```python
from shapely.geometry import Point
path = np.array([[0,0,0],[0,0,10],[4,0,16],[10,0,20]], float)
prof = Point(0, 0).buffer(1.4, quad_segs=8)       # circular cross-section, r=1.4
tube = trimesh.creation.sweep_polygon(prof, path, cap=True)
```

- Verified watertight. `cap=True` closes both ends.
- Path **must be smooth**: sharp corners make the swept profile self-intersect. Sample a
  Catmull-Rom/spline or use many small segments with gently changing direction.
- Vary the radius along the path by sweeping different profiles per segment and
  unioning the overlapping segments (or build a tapered path manually).
- A flat ribbon (leaf/vine relief) is `LineString.buffer(w)` extruded, not a round tube.
- Keep tangent slopes ≤45° for printability; a tube can curve, but the underside of a
  high arch overhangs.

### 2.5 Loft / taper / bevel with a convex hull

```python
def frustum(sx0, sy0, z0, sx1, sy1, z1):
    bot = rect_pts(sx0, sy0, z0); top = rect_pts(sx1, sy1, z1)
    return trimesh.convex.convex_hull(np.vstack([bot, top]))
```

- Verified: hull of two rectangles = a beveled/tapered solid.
- Use for 45° chamfers, capital flares, anvil waists, tapered legs.
- Hull only works for **convex** profiles; for concave lofts, union stacked extruded
  slices or use a swept polygon.

### 2.6 Organic unions (trees, canopies, leaf piles, bushes)

```python
lobes = []
for p, r in spots:
    s = trimesh.creation.icosphere(subdivisions=2, radius=r)
    s.apply_translation(p); lobes.append(s)
canopy = union(lobes, engine="manifold")
# optional: soften
canopy = trimesh.smoothing.filter_taubin(canopy, lamb=0.5, nu=0.53, iterations=8)
```

- Overlap lobes ≥0.2–0.5 mm so the union is one body.
- Taubin/Humphrey smoothing softens the seams but can **shrink and tear** thin necks;
  re-check watertight/body count. Don't smooth below 0.6 mm features.
- For a very lumpy organic skin, voxel-remesh: voxelize the union, then
  `trimesh.voxel.ops.matrix_to_marching_cubes` at a pitch ~0.6–1.0 mm; repair + smooth.
  This is slower; use only when the sphere-union facets are unacceptable.

### 2.7 Noisy / eroded surfaces (rock, dirt, bark)

- **Heightfield**: sample a grid, set `z = base + noise(x,y)`, build a watertight solid
  by duplicating the grid at z=0 and stitching the sides. Good for dirt/rock.
- **Voronoi plates**: generate cell polygons (scipy.spatial.Voronoi, clip to the tile),
  inset each cell for a crack, scale the top loop inward, and hull bottom→top loops.
  Verified: gives cracked rock plates at varied heights.
- **Ridged noise** for bark: `h = 1 - |sin(kx)|` etc.; keep amplitude small so slopes
  stay ≤45°.
- Cracks/grooves are subtractive V- or box-cutters; keep groove width ≥0.6 mm.

### 2.8 Scatter and dressing

- Deterministic `np.random.default_rng(seed)`; pick positions on a disk/surface, reject
  overlaps, tilt small pieces.
- Every scatter piece must **intersect** the parent (embed 0.2–0.5 mm) or the body-count
  gate fails. Coins on a mound: sit them partly into the mound.
- For leaves: extrude a serrated leaf Polygon ~1.0–1.4 mm thick, tilt and embed.

### 2.9 Boolean detail (planks, straps, seams, rivets)

- Plank grooves: subtract boxes (0.6–1.0 wide, 0.4–0.8 deep) on the face.
- Iron straps: union raised boxes (0.6–1.0 proud) with rivets (small spheres/cylinders)
  half-embedded.
- Beveled joints: a wide shallow cut + a narrow deep cut (two boxes) reads as a chamfer.
- Cutters must not intersect magnet pockets/slots (z≈3 base band).

### 2.10 Print orientation patterns

- **Flat panel** (door, arch, wall art, vine relief): print face-down or face-up. Best
  for crisp relief and zero overhangs. Build the profile in XY and extrude Z.
- **Upright** (teapot, lamp, tree, chair, anvil): the bed contact is the base. Branches,
  handles, shade sides must stay ≤45°; a handle loop's upper arc is an overhang — either
  thicken/brace it below, split it, or print the handle as a separate flat piece.
- Hollow vessels: print opening-up (bowl/shade) so the inside is a cone, not a ceiling;
  a shade that flares upward prints with its wide end down.
- A round arch/intrados is a horizontal ceiling at the crown → print the arch panel
  **flat** (the hole is in the bed plane) or use a pointed/45° arch.

## 3. Shape recipes (what the lab tests)

| shape | core techniques | print orientation |
|---|---|---|
| teapot | revolve body + lid, swept spout, torus/swept handle | upright |
| tree | tapered trunk (revolve/loft), swept branches, lobe canopy | upright |
| vines | swept tube on a helix/S path + extruded leaves on a thin plate | flat panel |
| chair | boxes/capsules legs, hull-rounded seat, slat back | upright |
| lamp | revolve base/stem, cone/frustum shade (solid or open-up) | upright |
| leaf pile | Voronoi/heightfield mound + extruded serrated leaves | flat |
| wood door | rounded-rect leaf, plank grooves, raised straps/rivets, ring | flat |
| metal door | plates/seams/rivets, central wheel, hatch | flat |
| arch | extruded profile with an inner opening (round/pointed/square) | flat panel |
| anvil | lofted base/waist/top + cone horn | upright |

## 4. The shape-lab loop

1. Build one variant in **print orientation**; ensure `is_watertight`, `body_count == 1`.
2. Export an STL and a single-part GLB.
3. Render **metrics-only** (`SHOOT_METRICS=1 SHOOT_ONLY_METRICS=1`) → `m_iso/m_macro/m_top`
   on magenta, HUD hidden.
4. `verify_nature.py <stl> <tag> --no-shoot --print` → geometry + metrics + rubric.
5. Read the images + report; one change at a time; 10 verified variants per object.
6. **Blind sub-agent**: hand only the 3 neutral images (`blind/img1..3.png` copied to a
   neutral path) + the minimal prompt. It must guess the object before scoring. Record
   the guess; a wrong guess is a form defect — interrogate, then fix the form.
7. Log discoveries here.

## 5. Lab results (10 verified variants per object)

Run: `lab/shapes` worktree, `src/shape_lab.py --shape X --sweep 10`. Each variant =
build → 3 flat-magenta metrics renders → `verify_nature.py <stl> --no-shoot --print`
→ geometry + metrics + rubric. Then a fresh blind sub-agent guessed the object from
only the 3 neutral images.

| object | variants | best ratio | print note | blind guess (before refinement) |
|---|---|---|---|---|
| teapot | 10/10, 1 body | 0.42 | overhang 0.14–0.16 | **teapot** (high) |
| tree | 10/10, 1 body | 0.67 | overhang 0.06–0.12 | **tree** (medium; broccoli/mushroom rejected) |
| vines | 10/10 (2 early 2-body) | 0.75 | overhang ~0 | *S-ridge tile* (miss) |
| chair | 10/10, 1 body | 0.75 | overhang 0.24 | **slatted bench/pew** (medium) |
| lamp | 10/10, 1 body | 0.58 | overhang 0.23 | *domed lid with pegs* (miss) |
| leaf pile | 8/10, 1 body | 0.83 | overhang 0.03–0.04 | *rubble / leaf litter* (partial) |
| wood door | 10/10, 1 body | 0.75 | overhang ~0.01 | *hatch/trapdoor* (miss) |
| metal door | 10/10, 1 body | 0.67 | overhang ~0.001 | *floor hatch / vault wheel* (miss) |
| arch | 10/10, 1 body | 0.83 | overhang 0 | **archway/doorway surround** (medium) |
| anvil | 10/10, 1 body | 0.67 | overhang 0.07 | **blacksmith's anvil** (high) |

After purpose-cue refinements (vines, lamp, wood/metal door, leaf pile), second blind pass:

| object | refinement | blind guess (after) |
|---|---|---|
| vines | removed square plate; free helical tendril + real leaves | **spiral fern / frond ornament** (partial) |
| wood door | tall leaf + hinge barrels/straps + latch + ring | **wooden plank door leaf** (medium-high) ✓ |
| metal door | tall leaf + hinges + central locking wheel | **vault/bank door leaf** (medium) ✓ |
| lamp | wick + flame at the spout tip | *crank / valve fixture* (miss) |
| leaf pile | thicker leaves + rounded lobes + vein | *rose / succulent on a disc* (miss) |

## 6. Discovery log

- **Isometric concept plates beat top-down plates for floors/textures** (nature2
  round 2): draw the top as a faceted heightfield so each colour blob carries
  real relief, and draw only chunky printable objects on it (fused blunt-rib
  tufts, thick stems, faceted stones). Thin grass blades look fine from above
  but read as sprigs in iso and will not print. Template:
  `sets/nature2/src/canvas/iso.html` + `render_iso.py`; standing rule in
  `docs/SHAPE-GUIDE.md` §6.

- **2026-12-08 (tooling)** — verified `revolve` profile is `(radius, z)` about Z; `cap`
  does not change a closed profile. `sweep_polygon` is watertight with `cap=True`.
  `cone` is base-at-z=0, not centered. `build123d` absent; no BREP fillets.
- **Flat slabs default to "tile/hatch".** A square flat plate + decoration is read as a
  floor tile/hatch unless the form carries a purpose affordance. Doors need **hinges**
  (barrels + straps) + a **latch/ring** + a **tall** aspect; hinges are the strongest
  door cue. A bare wheel plate reads as a hatch, not a door.
- **Color is correctly ignored by the blind verifier.** The guess follows form,
  openings, relief, scale, and affordances; do not use preview colour to "explain" a
  piece, and do not color-code a piece to tell the verifier what it is.
- **The nature rubric is a poor aesthetic score for non-organic props.** A correct
  teapot scores 0.42 ("simple silhouette") because the rubric rewards lobed/broken
  organic silhouettes. The **blind guess is the primary signal**; the ratio is a
  tripwire, not the verdict.
- **A rosette is not a leaf pile.** Pointed, radially arranged leaves read as
  petals/rose. A leaf pile wants **lobed leaves, chaotic scatter, varied height, and a
  low irregular heap**, not a symmetric spiral on a round rim.
- **Connectivity of scatter:** every leaf/branch must be embedded ≥0.2–0.5 mm into a
  parent or a mound. Seating leaves on a low mound took the leaf pile from 5–12 bodies
  to 8/10 one-body variants; random heights can still detach a leaf.
- **Horizontal cantilevers are the recurring print failure** (teapot handle, lamp
  arms, anvil horn): a loop or horn whose underside is near-horizontal needs >45°
  overhang support. Truncate horn tips (≥0.6 mm), thicken/support loops, or tilt the
  feature up. Flat door/arch panels print with ~0 overhang.
- **Flat panels are the easiest reliable prints:** extruded profile + subtractive seams
  + embedded rivets/straps. It is the *read* that fails (hatch vs door), not the print.
- **Fast lab loop:** `SHOOT_ONLY_METRICS=1` + 900×700 @1x dropped the per-variant time
  from ~40 s to ~11 s, making 100 verifier runs feasible. Keep the browser out of the
  hot loop if you need more (batch a whole sweep in one page).
- **Blind protocol hygiene:** copy the 3 images to neutral names/directories; never put
  the tag, model, part name, material, theme, spec, report, or rationale in the prompt.
  A wrong guess is a form-communication defect — interrogate ("what would change your
  guess?") and fix geometry, not the prompt.
- **Remaining misses / next iterations:** (1) lamp still reads as a crank/teapot —
  use a large, unmistakable flame (tall teardrop) or a separate printed shade;
  (2) leaf pile still reads as a rosette — lobed leaves + chaotic heap, no round rim;
  (3) tree needs bark grooves / leaf scallops and flattened canopy undersides;
  (4) anvil needs a truncated horn tip and a 45° top-flare (currently a slab overhang);
  (5) chair slats/legs want thickness and seat plank grooves; (6) arch wants a door
  rebate or voussoir band to read as a passage rather than a frame.
