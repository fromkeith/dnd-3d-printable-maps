# Shape & form guide — representational props

Use this for any shape that is **supposed to read as something**: teapot, tree, vine,
chair, lamp, leaf pile, wood/metal door, arch, anvil, statue, etc. The tile/connector
rules still apply (`docs/DESIGN-RULES.md`); this adds the **form-communication** layer
and the verification loop that caught the failures the metrics missed.

Full technique catalogue, the 10-object results table and the discovery log:
**`docs/SHAPE-TECHNIQUES.md`**. Blind prompt + anti-self-deception rules:
**`docs/AGENT-LOOP.md`**.

## 1. The verification loop (required for every shape change)

1. Build **one** variant in **print orientation**; check `is_watertight`,
   `body_count == 1`.
2. Render metrics-only: `SHOOT_METRICS=1 SHOOT_ONLY_METRICS=1` → `m_iso/m_macro/m_top`
   on a flat magenta field, HUD hidden (900×700 is enough; ~10 s/variant).
3. `verify_nature.py <stl> <tag> --no-shoot --print` → geometry + metrics + rubric.
4. **Blind read (the primary signal).** Hand a fresh sub-agent **only** the three
   neutral images + the minimal prompt. It must **guess what the object is and what it
   is for before scoring**. Never give it the tag, model/part name, material, theme,
   spec, report, or your rationale. Preview colour is **not** a purpose cue. A wrong
   guess is a form-communication defect.
5. Interrogate **without revealing the answer**: "which features drove that?", "what
   did you think X was?", "what would make it read as Y?", "would a different colour
   change it?" (usually no).
6. Make **one** change; re-run. Log it. Revert changes that do not move the guess or a
   gate.
7. Printability gate: no floaters, features ≥0.6 mm, overhangs ≤45°, one body. **Read
   and print are separate axes**: fix the read first, then the print (or vice versa,
   but do not confuse them).

The deterministic rubric is a **tripwire**, not the verdict. It scored a correct teapot
0.42 because it rewards lobed organic silhouettes. The blind guess is the verdict.

## 2. Form-communication rules (what actually moved the read)

1. **Put the purpose in the silhouette.** One dominant, unambiguous affordance —
   hinges + latch for a door, a spout + flame for a lamp, a curling stem + leaves for a
   vine, a spoked wheel for a vault door.
2. **An affordance must dominate, not garnish.** A small flame or a neat radial leaf
   arrangement did not fix the read; the cue must be the largest/clearest feature.
3. **Subtraction beats decoration when the base misleads.** A square plate made a vine
   read as a tile; removing the plate and making a free tendril fixed most of it.
4. **Arrangement and proportion encode meaning.** Radial symmetry reads as a
   symbol/flower; chaotic, varied, overlapping placement reads as a pile/debris. A tall
   aspect reads as a door; a square flat slab reads as a hatch/tile.
5. **Colour is not a cue.** The blind verifier ignores it (correctly). Do not use paint
   to explain a piece, and do not colour-code a piece to tell the verifier what it is.
6. **Read ≠ print.** Flat panels print beautifully but can misread; organic forms read
   well but create the print failures. Gate both.
7. **Connectivity is design, not cleanup.** Embed every decorative add 0.2–0.5 mm into
   a parent; seat scatter on a mound. A leaf that looks attached can still be a floater.
8. **Horizontal cantilevers are the recurring print failure** (teapot handle, lamp
   arms, anvil horn). Truncate tips (≥0.6 mm), thicken/support loops, or tilt the
   feature up. A flat door/arch panel has ~0 overhang.
9. **Prove it with the blind read, not the metric.** Record the guess and the
   interrogation in the ledger/report; if the guess is wrong, change the form — never
   reveal the intended answer to "fix" the verifier.

## 3. Printability patterns by form

- **Flat panel** (door leaf, arch, wall art, vine relief): profile in XY, extrude the
  thickness, print flat. ~0 overhang; subtract seams; union/embed straps, rivets,
  hinges. The read, not the print, is the hard part.
- **Upright vessel/prop** (teapot, lamp, chair, anvil): flat base; the risk is the
  handle/loop/horn/spout as a horizontal cantilever. Hollow vessels print opening-up;
  a shade prints wide-end-down. Truncate horn/antenna tips.
- **Organic union** (tree, bush, leaf pile): overlapping blobs + smoothing or a voxel
  remesh; every leaf/lobe embedded; seat scatter on a low mound; keep features ≥0.6 mm.
- **Surface relief** (rock, dirt, bark): Voronoi/heightfield; clip to the footprint;
  keep slopes ≤45°; grooves ≥0.6 mm.

## 4. Pre-flight checklist

- [ ] One-sentence purpose.
- [ ] One dominant affordance — is it the largest/clearest thing in the silhouette?
- [ ] Silhouette-only thumbnail: can you name it with no context?
- [ ] Fresh blind sub-agent guessed the object/purpose; the guess is recorded.
- [ ] If the guess was wrong: the interrogation produced a concrete form change.
- [ ] Colour was not used as a cue.
- [ ] Print orientation declared (flat panel vs upright).
- [ ] One connected body; no floaters; features ≥0.6 mm; overhangs ≤45°.
- [ ] Geometry/metrics gates pass; ledger updated.

## 5. The shape lab

- **`src/shapes.py`** — parametric generators for teapot, tree, vines, chair, lamp,
  leaf pile, wood door, metal door, arch, anvil (`SHAPES`, `build(name, variant)`).
- **`src/shape_lab.py`** — one variant = build → metrics-only render → verify → ledger →
  a **neutral blind kit** (`tmp/blind/caseNN/img1..3.png`, mapping in
  `tmp/shapes/cases.json`). The blind kit deliberately contains no name/tag.
- **`src/shoot.py`** — `SHOOT_ONLY_METRICS=1` renders just the three magenta metrics
  views (fast mode); the normal 10-view render is unchanged.

```powershell
$env:TEMP="C:\code\dnd-map\tmp"; $env:TMP="C:\code\dnd-map\tmp"
$env:PLAYWRIGHT_BROWSERS_PATH="C:\code\dnd-map\.cache\ms-playwright"
# terminal 1: .venv\Scripts\python.exe src\serve.py 8399
.venv\Scripts\python.exe src\shape_lab.py --shape teapot --sweep 10
.venv\Scripts\python.exe src\shape_lab.py --list
```

The investigation itself is on branch **`lab/shapes`** (worktree
`C:\code\dnd-map-lab\dnd-map`); the lab and guide are also in the main tree.

## 6. Use it for the tile set too

The same rules apply to themed pieces in `parts.glb` and to new props: a themed wall is
still a wall (read), a statue must read as a dwarf, a door must read as a door. When a
piece's *identity* matters, run the blind read on it; when only its *fit* matters, the
geometry/spec gates are enough.

### Concept art is drawn in isometric (standing rule)

Flat top-down plates hide how a texture will actually build as 3D. New floor /
wall / surface concept art is drawn in **isometric** first, using the 
ature2
iso painter as the template (sets/nature2/src/canvas/iso.html +

ender_iso.py; copy and swap the SPECS):

- the top surface is a faceted **heightfield**, so every colour blob has real
  relief; cast shadows and depth sorting show occlusion and scale honestly;
- render a **colour-removed clay plate** of the same concept: every colour zone
  must carry a named 3D **micro-texture** (grooves, herringbone stitch/weave,
  quilted clump cells, diamond crosshatch + dimples, stipple dots, mini-waves,
  crisscross crackle, carved petal grooves). Smooth blobs and paint-only zones
  are not texture;
- **floors are low-relief fused surfaces, not miniatures**: no standing grass
  blades/fans, stems or cup flowers (they print brittle and read as props).
  Motifs are flat/embossed (<= ~0.75 mm high), broad (>= 0.6 mm), and fused
  to the heightfield; the floor is a texture you could stand a miniature on;
- wall/prop silhouettes still follow the form rules: one dominant read, varied
  masses (no lollipop row), gnarled/peeking supports, hidden foot covered by a
  natural bank;
- every procedural pattern gets periodic **noise warp + patchy wear + natural
  undulation** so it does not look machine-stamped.

The full sequence - concept clay + painted blind reads, mono-first build, clay
blind read, paint, gates, evidence pack and when to interrupt the human - is
**docs/ART-FLOW.md**. Example history: docs/reference/nature2/README.md and
concept/round2_iso_floors.png / 
ound2_built_clay.png / 
ound3_walls_clay.png.
