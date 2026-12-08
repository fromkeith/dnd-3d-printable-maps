# Nature reference board

This folder is the visual anchor for the verifier. It is deliberately small: a
target palette plus slots for real photos.

## Files

- `palette.json` — **source of truth** for the material families (moss, dirt,
  stone, wood, metal, gold, cloth), target hex clusters, Lab radius, and expected
  roughness/metalness. `src/verify_nature.py` reads this; `src/make_palette_board.py`
  renders `palette.png` from it.
- `palette.png` — generated swatch board; do not hand-edit.
- `manifest.json` — licensed photo slots. Add 2–4 photos per material and list
  the filenames here.
- `photos/` — put the images here (create it when you add the first one).

## Adding photos

1. Prefer your own photos or clearly licensed (CC0/CC-BY) images. Record the
   source and licence next to the file (a `SOURCES.md` in this folder is fine).
2. Name them `<material>_<nn>.<jpg|png>` (e.g. `moss_01.jpg`).
3. Add the filename to `manifest.json` under the matching material.
4. Crop to the material, not the whole landscape. The validator is looking for
   albedo range, clump scale, edge break-up, and how the material sits in a
   crevice—not a pretty vista.
5. If you want reference similarity metrics, render/crop a photo to the **same
   camera and framing** as the model view and pass it with
   `python src/verify_nature.py ... --ref path/to/aligned.png`. Otherwise the
   photo is for the human/VLM rubric only; SSIM on unaligned images is noise.

## What "good" looks like at 28 mm

- Moss: 5–25 mm patches, 0.6–1.5 mm proud, broken edges, in mortar/corners,
  brighter than the wet stone or bark underneath.
- Grass: 3–8 mm clumps, 4–9 mm tall, 0.8–1.2 mm blade bases, clustered—not a
  lawn.
- Dirt: warm browns, obvious value variation, pebbles and leaf litter embedded
  into the ground, not floating on it.
- Stone: warm grey with mottling, crisp readable mortar; not flat white plastic.
- Wood: mid brown with darker fissures, visible end grain/rings at cut ends.
- Metal: dark neutral with restrained highlights; gold is the only saturated
  metal in the set.
