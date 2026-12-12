# Nature verifier reference (Phase 4)

`src/verify_nature.py` is the deterministic half of the loop: geometry gates,
image metrics, a provisional rubric, coaching, and a ledger. The judgement half
(the human/VLM critique prompt and anti-self-deception rules) is in
`docs/AGENT-LOOP.md`.

## Files

| File | Role |
|---|---|
| `src/verify_nature.py` | one-command verifier |
| `src/shoot.py` | renderer; `SHOOT_METRICS=1` adds the magenta metrics views |
| `docs/AGENT-LOOP.md` | operational loop + critique prompt |
| `docs/reference/nature/palette.json` | material-family source of truth |
| `src/make_palette_board.py` | derives `docs/reference/nature/palette.png` |
| `docs/reference/nature/manifest.json` | licensed photo slots |

## Commands

```powershell
# whole scene
.venv\Scripts\python.exe src\verify_nature.py assembly.glb verify --shoot

# one part, isolated
.venv\Scripts\python.exe src\verify_nature.py parts.glb mossy `
  --target wall_mossy --isolate --shoot

# nature floor tiles: mixed 3x3 field + same-tile 2x2 seam blocks
.venv\Scripts\python.exe src\verify_nature.py nature_field.glb nature_tiles --shoot
.venv\Scripts\python.exe src\verify_nature.py nature_repeat.glb nature_repeat --shoot

# one floor tile (3x3 field node name)
.venv\Scripts\python.exe src\verify_nature.py nature_field.glb t_moss `
  --target floor_moss_01 --isolate --material auto --shoot
.venv\Scripts\python.exe src\verify_nature.py nature_field.glb t_maple `
  --target floor_maple_02 --isolate --material auto --shoot

# one 3D prop (catalog scene)
.venv\Scripts\python.exe src\verify_nature.py parts.glb n_bush `
  --target bush --isolate --material moss --shoot

# analyze existing renders (no server needed)
.venv\Scripts\python.exe src\verify_nature.py assembly.glb verify --no-shoot

# print-orientation mesh + print gates
.venv\Scripts\python.exe src\verify_nature.py part.stl part --print --thickness --no-shoot

# aligned reference
... --ref path\to\aligned.png --ref-mask path\to\white_on_black.png

# CI-style failure
... --strict
```

## What is measured

### Geometry

- watertight, volume, one connected body, triangle count, extents (per part).
- optional: overhang fraction (bed-facing bottom excluded), bed-contact fraction,
  voxel-EDT thickness proxy (5th percentile). These are only trustworthy on a
  print-orientation STL/single part; on a GLB scene the report says so.
- with `--target`, the geometry table is filtered to that part. The target is a
  **GLB node name**. Nature floor tiles use a row/column suffix
  (`floor_dirt_00`, `floor_moss_01`, `floor_maple_02`); the 3D props are in
  `parts.glb` (`bush`, `grass_tuft`, ...). Targeting a missing name hides
  everything and produces an empty magenta frame.
- A single floor tile is a square, so its isolated silhouette score is low by
  design. Judge a tile by its macro and by the `nature_repeat` 2x2 same-tile
  blocks, not by the single-tile silhouette.

### Image (from the flat-magenta metrics views)

- **coverage** - foreground pixels / frame.
- **clipped** - foreground touches an image edge.
- **complexity** - perimeter^2 / (4*pi*area); 1.0 is a circle, ~1.27 a rectangle,
  higher is a broken/lobed silhouette.
- **edge_frac** - fraction of foreground pixels with a Sobel gradient above 0.12.
- **detail_ratio** - fine Laplacian energy / coarse (Gaussian 2) energy.
- **colorfulness** - Hasler-Susstrunk colourfulness.
- **deltaE** - mean CIE76 Lab distance from each foreground pixel to the nearest
  palette swatch; `family_coverage` is the nearest-family histogram.
- **expected_fraction / expected_deltaE** - when `--material` is set.
- **periodicity** - normalized off-centre autocorrelation peak (0..1). A tiled
  pattern correlates at a non-zero shift; intentional stone courses can trigger it.
- **entropy** - luminance histogram entropy (reported, not scored).

The three cameras are aggregated deliberately:

- `iso` -> silhouette, composition, coverage.
- `macro` -> material/colour, close-up periodicity.
- `top` -> layout/coverage.
- detail uses the **max** edge/detail across views (a smooth prop in the macro must
  not erase relief visible elsewhere).
- repetition uses the **median** periodicity (a real repeated pattern shows in more
  than one angle).

## Blind verifier (required)

The judgement half is a **fresh sub-agent**, not this deterministic report.
`verify_nature.py` writes a neutral kit under `blind/`: three HUD-free renders with
neutral names (`img1..3.png`) and `blind_prompt.md`. The sub-agent is told **only**
"this is a 3D-printable D&D tile"; it must **guess the object and its purpose before
scoring**. It is never given the tag, model name, part name, material, theme, spec,
geometry report, or author rationale. **Preview colour is not a purpose cue.**

The agent records the guess and the follow-up interrogation in `blind_verdict.md` (the
file is created as a template; do not overwrite a filled one). The deterministic scores
and rubric below are a **tripwire**, not the verdict; the blind guess is the primary
signal. Full protocol + prompt: `docs/AGENT-LOOP.md`.

## Provisional rubric

| Dimension | 0 | 1 | 2 |
|---|---|---|---|
| silhouette | blob/sphere | some form | broken, lobed, multi-scale |
| composition | clipped/empty | tight | margin + coverage 5-85% |
| detail | flat | some meso | edge + multi-scale energy |
| variation | single colour | some | albedo/palette variation |
| repetition | strong periodic peak | moderate | no strong peak |
| printability | fails | warnings/not evaluated | gates pass |
| reference | poor SSIM | loose | aligned reference matches |

Pass: ratio >= 0.70, no 0 in silhouette/detail/composition, and no hard geometry
failure. A flat render is `refine` (or a `--strict` failure), not a crash.

## Outputs

```
tmp/verify/<tag>/report.json
tmp/verify/<tag>/report.md
tmp/verify/<tag>/contact.png
tmp/verify/<tag>/m_iso.png
tmp/verify/<tag>/m_macro.png
tmp/verify/<tag>/m_top.png
tmp/verify/<tag>/blind/img1.png  HUD-free image for the blind sub-agent (iso)
tmp/verify/<tag>/blind/img2.png  macro
tmp/verify/<tag>/blind/img3.png  top
tmp/verify/<tag>/blind/blind_prompt.md   minimal prompt (no tag/model/part/material)
tmp/verify/<tag>/blind/blind_verdict.md  guess + interrogation, filled by the agent
tmp/verify/ledger.jsonl
```

`report.json` keys:

```
generated, model, model_path, tag, target, expected_material,
paths {contact, report, metrics}, thresholds, geometry,
metrics {iso|macro|top -> {silhouette, texture, palette, periodicity}},
reference {ssim, mask_iou, image, mask},
score {scores, scored_total, max_total, ratio, hard_fail, passed, verdict, evidence},
coaching [{severity, dimension, action}], command
```

## Exit codes

- `0` - no hard failure (aesthetic warnings may remain).
- `1` - geometry/empty-render hard failure, or `--strict` and the rubric failed.
- `2` - render/setup failure (usually `serve.py` not running).

## Example runs

| tag | model | target | verdict | ratio | what it flagged |
|---|---|---|---|---|---|
| `final_v` | `assembly.glb` | whole scene | accept | 0.90 | silhouette is a box (1/2) |
| `mossy_v` | `parts.glb` | `wall_mossy` | refine | 0.40 | pre-Phase-1: blob silhouette, low detail, flat grey-green base, periodic courses |
| `mossy_p1` | `parts.glb` | `wall_mossy` | refine | 0.60 | Phase 1: stone + upward moss patches, more detail; still blob geometry + periodic courses |

## Limitations

- Palette distance is measured on a lit render, not albedo. Lighting/AO shifts Lab.
- Periodicity is a tripwire; stone courses can be intentional.
- Print gates on a GLB are in assembly pose.
- SSIM needs an aligned reference; `--ref-mask` needs a white-on-black binary mask.
- The verifier cannot judge narrative/playability; it catches encoded failure modes.
