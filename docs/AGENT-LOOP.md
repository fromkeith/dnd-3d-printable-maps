# Agent loop: build -> render -> verify -> coach

This is the operational version of the research in `docs/NATURE-RENDERING.md`
(§5 self-verification, §6 phases). The verifier is the deterministic half; the
critique prompt is the judgement half. Keep them separate. Full CLI/metric/report
reference: `docs/VERIFY-NATURE.md`.

For **representational/prop shapes** (teapot, tree, vine, chair, lamp, door, arch, ...),
the form-communication rules, printability patterns and the shape lab are in
**`docs/SHAPE-GUIDE.md`**. The blind-read protocol below is the same loop.

## One command

```powershell
$env:TEMP="C:\code\dnd-map\tmp"; $env:TMP="C:\code\dnd-map\tmp"
$env:PLAYWRIGHT_BROWSERS_PATH="C:\code\dnd-map\.cache\ms-playwright"

.venv\Scripts\python.exe src\build.py
# terminal 1, once:
.venv\Scripts\python.exe src\serve.py

# terminal 2, every iteration:
.venv\Scripts\python.exe src\verify_nature.py assembly.glb verify --shoot
```

Target one part (the useful mode for nature work):

```powershell
.venv\Scripts\python.exe src\verify_nature.py parts.glb mossy `
  --target wall_mossy --isolate --shoot
```

What the command does:

1. Runs `src/shoot.py` with `SHOOT_METRICS=1` if the metrics renders are missing
   or older than the model. This writes the normal 10-view set, the contact
   sheet, and three **flat-magenta** metrics renders (`m_iso`, `m_macro`, `m_top`)
   used for masking.
2. Loads the as-built mesh with trimesh and runs the geometry gates (watertight,
   volume, one body, triangle count; optional overhang/bed/thickness).
3. Segments the model from the magenta field and computes coverage, silhouette
   complexity, edge density, multi-scale detail, colourfulness, Lab palette
   distance, entropy, and an autocorrelation periodicity tripwire.
4. Scores the provisional rubric (0–2 per dimension), writes a JSON + Markdown
   report, copies the images, and appends a ledger entry.
5. Prints the verdict, the scores, and the top three fixes.

## Outputs

```
tmp/verify/<tag>/report.json     full metrics + scores + coaching
tmp/verify/<tag>/report.md       human-readable scorecard
tmp/verify/<tag>/contact.png     all 10 normal views
tmp/verify/<tag>/m_iso.png       maskable 3/4
tmp/verify/<tag>/m_macro.png     maskable close-up
tmp/verify/<tag>/m_top.png       maskable top
tmp/verify/<tag>/blind/img1..3.png  neutral HUD-free images for the blind verifier
tmp/verify/<tag>/blind/blind_prompt.md   minimal prompt (no tags/names/goals)
tmp/verify/<tag>/blind/blind_verdict.md  guess + interrogation (filled by the agent)
tmp/verify/ledger.jsonl          append-only run history
```

The source renders stay in `.claude/renders/` (gitignored). The `small/` copies
there are safe to read inline; the full renders are 2200 px and exceed the image
cap.

## Exit codes

- `0` — no hard failure. Aesthetic problems are in the report; read them.
- `1` — geometry/empty-render hard failure, or `--strict` and the rubric failed.
- `2` — render/setup failure (usually `serve.py` not running).

`--print` adds overhang/bed-contact/thickness gates. They are only trustworthy on
a print-orientation STL or a single part; on a GLB scene the report says so.
`--thickness` adds the voxel EDT proxy (slow); the slice gate (R7.8) remains the
authority.

## How to read a report

0. **Read the blind guess first.** `tmp/verify/<tag>/blind/blind_verdict.md` — did a
   sub-agent that was told only "this is a 3D-printable D&D tile" identify the object and
   its function, and from which features? If not, that is the highest-priority defect;
   interrogate it before polishing anything.
1. **Hard gates first.** If `health` is false or the mask is empty, stop. Fix the
   mesh or the framing; do not polish the render.
2. **Look at the contact sheet.** The metrics are tripwires; the image is the
   evidence. Read `m_iso`/`m_macro`/`m_top` when a metric looks surprising.
3. **Read the coaching list.** It is ordered blocker → major → minor → info.
   Take the first item, make **one** change, re-run.
4. **Check the ledger.** Compare this run with the previous one; if a change did
   not move a gate or a metric, revert it.

## Provisional rubric (the verifier's score)

| Dimension | 0 | 1 | 2 |
|---|---|---|---|
| Silhouette | blob/sphere | some form | broken, lobed, multi-scale |
| Composition | clipped/empty | tight | framed with margin, coverage 5–85% |
| Detail | flat | some meso | edge + multi-scale energy |
| Variation | single colour | some | albedo/roughness/palette variation |
| Repetition | strong periodic peak | moderate | no strong off-centre peak |
| Printability | fails | warnings/not evaluated | gates pass |
| Reference | poor SSIM | loose | aligned reference matches |

Pass: ratio ≥ 0.70 and no 0 in silhouette/detail/composition. The verifier's
scores are **provisional**; the final call is the human/VLM rubric below.

## Blind verifier sub-agent (required)

The verifier is a **fresh sub-agent** with no project context. It gets exactly the three
HUD-free renders and the prompt below. Nothing else: no model/tag/part name, no
material/theme, no spec, no geometry report, no ledger, no author rationale. It does
**not** know what the tile is meant to be.

**Colour is not a purpose cue.** Preview colours, tints and flat magenta backgrounds are
technical. The verifier must judge form, openings, connectors, slots, relief and scale —
not colour.

`verify_nature.py` writes the kit to `tmp/verify/<tag>/blind/`:
`img1.png` (iso), `img2.png` (macro), `img3.png` (top), plus `blind_prompt.md` and an
empty `blind_verdict.md`. Use the neutral image names; never paste the run tag or part
name into the prompt.

### Stage A — guess first

The sub-agent must say what it thinks the object is and what it is for **before** it
scores anything. This is the core signal: if the form does not communicate its job, no
rubric score can rescue it.

```text
You are a blind verifier for a 3D-printable tabletop tile for a D&D-style 1-inch grid.
You are shown three images of a single object. You are NOT told what the object is, what
theme or setting it belongs to, what it is meant to represent, or what the author
intended. Preview colours, material tints and flat backgrounds are technical/preview
artefacts, NOT reliable cues to the object's purpose. Do not infer from filenames.

Work in this order.

STAGE A - guess before scoring.
1. What do you think this object is? Name it.
2. What is it for, and how would a player use it? List the affordances you can see
   (openings, slots, connectors, relief, floor area, height, scale cues).
3. Which visible features drove your guess? Point to image regions.
4. What is ambiguous or unreadable? What alternatives did you consider and reject, and why?
5. Give your confidence (low/medium/high) and what evidence would change it.

STAGE B - generic rubric on the object you think it is (there is no intended answer).
Score each 0/1/2 with pixel-region evidence: silhouette, composition, detail, variation,
repetition, printability. Printability means: no floaters, features >=0.6 mm, overhangs
<=45 deg, one connected body. Do not reward extra detail that creates floaters, thin
features or overhangs.

STAGE C - defects and direction.
For each defect: LOCATION -> DEFECT -> SEVERITY (blocker/major/minor) -> LIKELY CAUSE ->
ONE FIX. Name the single highest-leverage change. State what would make you reject the
next iteration.
```

### Stage B — interrogate the guess (the useful part)

Record the guess in `blind/blind_verdict.md`, then ask follow-ups **without revealing the
intended answer**:

- "Which features drove that guess?"
- "What did you think the [feature] was?"
- "What would make it read as a different object or function?"
- "What is ambiguous or missing?"
- "Would a different colour change your guess?" (usually no — colour is not a cue)
- "What one geometric change would most improve the read?"

Decide from that: a wrong guess means the form is not communicating its purpose — fix
the geometry, not the prompt. A right guess still gets interrogated for what would make
the read *clearer*. Log the guess + answers in the ledger.

## Anti-self-deception rules

- **The verifier is a fresh sub-agent** with no memory of this project, prior runs, or
  the ledger. A verifier that remembers the goals can cheat.
- It sees **only** the three HUD-free images + the minimal prompt. Never give it the
  tag, model name, part name, material, theme, spec, geometry report, or author
  rationale.
- **Colour/tint/background is not a purpose cue.** Do not let it infer the object from
  preview colour; and do not colour-code a piece to "tell" the verifier what it is.
- **Art-first sets use two reads** (`docs/ART-FLOW.md`): a **clay** read for
  form (no paint - floor/wall/prop family must read from geometry alone) and
  a **painted** read for the surface design. Paint may name a material (grass
  vs earth) only after geometry has passed the clay gate; never let paint replace
  missing texture. Keep a `blind_verdict.md` for each mode.
- **Guess before score.** A verifier that scores first anchors on the rubric and stops
  telling you what the form actually communicates.
- **Do not correct a wrong guess by revealing the answer.** Ask which features drove it
  and what would change its mind; then fix the form.
- Never grade against the parameter you just typed (R7.9); grade the as-built mesh
  and the render.
- A model judging a model is not ground truth. Pair the blind VLM with the deterministic
  report and a human spot check.
- For high-variance choices (seed, scatter, species mix), generate 5–8 candidates
  and rank them. Do not hill-climb one seed; the score surface is threshold-like.
- One change per iteration. Keep a ledger. If a change does not move a gate or a
  metric, revert it.
- When a metric and the image disagree, the image wins for aesthetics; the gate
  wins for printability.

## Definition of done

- `src/build.py` exits 0.
- `verify_nature.py` has no hard failure.
- **A fresh blind sub-agent has guessed the object and its purpose** from the neutral
  images alone (recorded in `blind/blind_verdict.md`). If its guess is not the intended
  object/function, that mismatch is treated as a defect and the interrogation produced a
  concrete geometric direction. If it is correct, the interrogation still produced a
  "what would make it read clearer" direction.
- The colour was not used as a cue to purpose.
- You have actually read `contact.png` and the metrics renders.
- The verifier ratio is ≥ 0.70 (or the full 7-row rubric is ≥ 11/14 when
  printability/reference are evaluated), with no 0 in printability.
- The coaching list has no blocker/major item left, or each remaining one is
  explicitly accepted with a reason.
- Printability: one body, ≥ 0.6 mm features, ≤ 45° overhangs, slice gate clean.
- The next session can read the ledger and know what changed and why.

## Limitations (be honest)

- Palette distance is measured on a **lit render**, not albedo. Lighting/AO shifts
  Lab values; the palette is a target cluster, not an exact match.
- Periodicity is a normalized autocorrelation tripwire. Intentional stone courses
  can trigger it; read the image before "fixing" it.
- Print gates on a GLB are in **assembly pose**; use an STL/single part for real
  overhang/bed/thickness verdicts.
- SSIM needs an aligned reference. An unaligned photo is for the human/VLM pass
  only. `--ref-mask` expects a white-on-black binary mask, not a beauty render.
- The verifier cannot judge narrative, playability, or whether the moss looks
  *good*; it can only catch the failure modes we encoded.
