# Shape communication: the blind-read loop

When a generated shape must **read as something** — a prop, an organic model, a product
form, a character, an icon — numeric gates and pretty renders are not enough. A
watertight mesh can still read as the wrong object. Use a **blind read** as the fitness
function, then printability gates. This is the cross-project version of the rule; the
project-specific implementation is `docs/SHAPE-GUIDE.md` + `docs/SHAPE-TECHNIQUES.md`
in the dnd-map repo.

## The loop

1. Write **one sentence**: what is this, and what is it for?
2. Build **one** variant in print orientation; check watertight + one connected body.
3. Render **neutral** images (HUD/labels hidden, flat background, 3 angles).
4. **Blind read.** A fresh sub-agent gets only the images + one line of context
   ("a 3D-printable tabletop tile", "a product render"). It must **guess what the object
   is and what it is for before scoring**. Never give it the spec, goals, part/material
   names, palette intent, prior ledger, or the author's rationale. Preview colour is
   **not** a purpose cue.
5. **Interrogate without revealing the answer**: "which features drove that?", "what
   did you think X was?", "what would make it read as Y?", "would a different colour
   change it?"
6. Make **one** change; re-run. Log the guess and the change. Revert changes that do
   not move the guess or a gate.
7. Printability gates **separately**: one body, features >=0.6 mm, overhangs <=45 deg,
   no floaters. Read and print are different axes.

A wrong guess is a **form-communication defect**. Fix the form; never "fix" the
verifier by telling it the answer.

## Principles (learned from 10 object families)

- **Purpose in the silhouette.** One dominant, unambiguous affordance (hinges + latch
  for a door; spout + flame for a lamp; curling stem + leaves for a vine; a spoked wheel
  for a vault door).
- **An affordance must dominate, not garnish.** A small flame or a neat radial leaf
  arrangement does not fix the read. The cue must be the largest/clearest feature.
- **Subtraction beats decoration when the base misleads.** A square plate made a vine
  read as a tile; removing it fixed most of the read.
- **Arrangement and proportion encode meaning.** Radial symmetry = symbol/flower;
  chaotic overlap = heap/debris; tall = door; flat square = hatch/tile.
- **Colour is not a cue.** Do not use paint to explain a piece, and do not colour-code a
  piece to tell the verifier what it is.
- **Read != print.** Flat panels print at ~0 overhang but can misread; organic forms
  read well but create the print failures.
- **Connectivity is design, not cleanup.** Embed decorative adds 0.2–0.5 mm; seat
  scatter on a mound. A leaf that looks attached can still be a floater.
- **Horizontal cantilevers are the recurring print failure** (handle, horn, arm).
  Truncate tips (>=0.6 mm), thicken/support loops, or tilt the feature up.
- **The rubric is a tripwire, the guess is the verdict.** A nature-tuned rubric scored a
  correct teapot 0.42 ("simple silhouette"). Do not let the score overrule the read.

## Printability patterns by form

- **Flat panel** (door leaf, arch, wall art, relief): profile in XY, extrude the
  thickness, print flat; subtract seams; embed straps/rivets. ~0 overhang.
- **Upright vessel/prop** (teapot, lamp, chair, anvil): flat base; the risk is the
  handle/loop/horn/spout as a horizontal cantilever. Hollow vessels print opening-up; a
  shade prints wide-end-down. Truncate horn/antenna tips.
- **Organic union** (tree, bush, pile): overlapping blobs + smoothing or voxel remesh;
  every leaf/lobe embedded; seat scatter on a low mound.
- **Surface relief** (rock, dirt, bark): Voronoi/heightfield; clip to the footprint;
  keep slopes <=45 deg; grooves >=0.6 mm.

## Pre-flight checklist

- [ ] One-sentence purpose.
- [ ] One dominant affordance — is it the largest/clearest thing in the silhouette?
- [ ] Silhouette-only thumbnail: can you name it with no context?
- [ ] Fresh blind sub-agent guessed the object/purpose; the guess is recorded.
- [ ] If wrong: the interrogation produced a concrete form change.
- [ ] Colour was not used as a cue.
- [ ] Print orientation declared (flat panel vs upright).
- [ ] One connected body; no floaters; features >=0.6 mm; overhangs <=45 deg.
- [ ] Geometry/metrics gates pass; ledger updated.

## Reusable lab pattern

- `SHOOT_METRICS=1 SHOOT_ONLY_METRICS=1` renders just 3 flat-magenta metrics views
  (900×700 is enough; ~10 s/variant vs ~40 s for the full set).
- Copy the 3 images to **neutral** names/directories for the blind sub-agent; keep a
  private case→name map. Never put the tag/model/part name in the prompt or filenames.
- Sweep 10 parametric variants per object; keep a JSONL ledger of
  variant/watertight/bodies/ratio/verdict/print metrics; pick the best, then blind-read
  it. A sweep is the iteration; the blind read is the verdict.
- See `docs/SHAPE-TECHNIQUES.md` (dnd-map) for the full API/technique catalogue and the
  10-object results table.
