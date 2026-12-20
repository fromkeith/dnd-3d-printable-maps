#!/usr/bin/env python3
"""Pre-flight helpers for the art-first concept -> model flow (docs/ART-FLOW.md).

Two small, repeated jobs that used to be re-written ad hoc for every review:

  clay-glb <model.glb> [--out web/_clay_<stem>.glb] [--grey 172]
      Write a temporary, uniform neutral-grey copy of the GLB (same meshes,
      same node names, no region paint). Serve web/ as usual and shoot it
      with src/shoot.py to see the geometry without colour. The temp GLB is
      named `_clay_*.glb` (gitignored) - delete it after the review.
      Add `--targets a,b,c` to print the exact isolated shoot commands.

  blind-kit <tag> <img1> <img2> <img3> [--mode clay|painted] [--width 760]
      Write tmp/verify/<tag>/blind/img1..3.png (downscaled neutral copies),
      blind_prompt.md (minimal prompt for a fresh sub-agent) and an empty
      blind_verdict.md in the standard convention. The helper never reveals
      the part name, theme or intended answer in the prompt.

Examples:
    python src/art_flow.py clay-glb web/nature2.glb --targets wall_boulder,wall_log
    python src/art_flow.py blind-kit nature2_walls_clay clay/iso1.png clay/iso2.png clay/iso3.png --mode clay
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent


def _need(path: Path, what: str) -> None:
    if not path.exists():
        sys.exit(f"art_flow: {what} not found: {path}")


def cmd_clay_glb(args: argparse.Namespace) -> int:
    import trimesh

    src = Path(args.glb).resolve()
    _need(src, "GLB")
    out = Path(args.out).resolve() if args.out else src.with_name(
        f"_clay_{src.stem}.glb")
    g = int(args.grey)
    if not 0 <= g <= 255:
        sys.exit("art_flow: --grey must be 0..255")
    sc = trimesh.load(str(src))
    if not hasattr(sc, "geometry") or not sc.geometry:
        sys.exit(f"art_flow: {src} is not a scene GLB with named geometry")
    for _, mesh in sc.geometry.items():
        n = len(mesh.vertices)
        mesh.visual = trimesh.visual.ColorVisuals(
            mesh, vertex_colors=np.tile([g, g, g, 255], (n, 1)))
    sc.export(str(out))
    print(f"wrote {out}")
    print("meshes:", ", ".join(sc.geometry.keys()))
    targets = [t.strip() for t in (args.targets or "").split(",") if t.strip()]
    if targets:
        print("\nserve web/ with `python src/serve.py`, then render each target:")
        for t in targets:
            print(f'  $env:SHOOT_ISOLATE="1"; $env:SHOOT_TARGET="{t}"; '
                  f'.venv\\Scripts\\python.exe src\\shoot.py {out.name} clay_{t}')
    print("\ndelete the temporary _clay_*.glb after the review.")
    return 0


def _prompt(mode: str, paths: list[str]) -> str:
    files = "\n".join(paths)
    if mode == "clay":
        material = ("Each image is a 3D-printable D&D tabletop piece shown in "
                    "a single neutral clay material with no paint.")
        colour_note = ("There is no colour: judge only form, silhouette, "
                       "relief, texture, openings and scale.")
    else:
        material = ("Each image is a 3D-printable D&D tabletop piece with its "
                    "surface colours present.")
        colour_note = ("Colour is part of the designed surface, not a label: "
                       "judge the whole surface and say what the colour is "
                       "contributing.")
    return f"""You are doing a blind visual read. Look ONLY at these three image files (use your image-reading tool on each path; do not open, search, or list any other files in the workspace):

{files}

{material} {colour_note} You are NOT told what the piece is, its part name, theme, setting, or author intent. Do not infer from filenames.

Before any critique, for EACH image separately:
1. Guess what the piece is (one or two plain words for the object/surface) and what it is for in a tabletop game.
2. State your confidence (low/medium/high) and the specific visual features/silhouette/texture that drove the guess.
3. Note anything confusing or anything that does not read clearly.
4. Score how well it would read on a tabletop at arm's length, 1-5.

Then give a short overall verdict. Be honest and concise; do not assume all three are meant to be different things.
"""


def cmd_blind_kit(args: argparse.Namespace) -> int:
    imgs = [Path(p).resolve() for p in args.images]
    for i, p in enumerate(imgs, 1):
        _need(p, f"image {i}")
    if len(imgs) != 3:
        sys.exit("art_flow: blind-kit needs exactly 3 images (iso, macro/other, top or 3 pieces)")
    out = ROOT / "tmp" / "verify" / args.tag / "blind"
    out.mkdir(parents=True, exist_ok=True)
    width = int(args.width)
    for i, p in enumerate(imgs, 1):
        im = Image.open(p).convert("RGB")
        if im.width > width:
            im = im.resize((width, round(im.height * width / im.width)),
                           Image.LANCZOS)
        im.save(out / f"img{i}.png", optimize=True)
    # absolute paths in the prompt, exactly as a sub-agent must read them
    paths = [str(out / f"img{i}.png") for i in range(1, 4)]
    (out / "blind_prompt.md").write_text(_prompt(args.mode, paths),
                                         encoding="utf-8")
    verdict = out / "blind_verdict.md"
    if not args.force and verdict.exists():
        print(f"kept existing {verdict} (use --force to reset)")
    else:
        verdict.write_text(
            f"# Blind read — {args.tag} ({args.mode})\n\n"
            f"Prompt: `{out / 'blind_prompt.md'}`\n"
            f"Images: img1.png, img2.png, img3.png (fresh sub-agent; only these "
            f"3 images + the prompt).\n\n"
            "| img | guess | confidence | score /5 | what drove the guess / confusion |\n"
            "|---|---|---|---|---|\n"
            "| 1 |  |  |  |  |\n"
            "| 2 |  |  |  |  |\n"
            "| 3 |  |  |  |  |\n\n"
            "## Verdict / recurring confusion\n\n"
            "## Follow-up geometry direction (one change)\n",
            encoding="utf-8")
    print(f"wrote {out}")
    for i, p in enumerate(paths, 1):
        print(f"  img{i}: {p}")
    print(f"  prompt: {out / 'blind_prompt.md'}")
    print(f"  verdict: {verdict}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Art-first pre-flight helpers: neutral clay GLB + blind kit.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("clay-glb", help="write a uniform neutral-grey copy of a GLB")
    c.add_argument("glb")
    c.add_argument("--out", default=None)
    c.add_argument("--grey", type=int, default=172)
    c.add_argument("--targets", default="",
                   help="comma-separated part names to print shoot.py commands for")
    c.set_defaults(fn=cmd_clay_glb)

    k = sub.add_parser("blind-kit", help="write tmp/verify/<tag>/blind/ kit")
    k.add_argument("tag")
    k.add_argument("images", nargs=3)
    k.add_argument("--mode", choices=("clay", "painted"), default="clay")
    k.add_argument("--width", type=int, default=760)
    k.add_argument("--force", action="store_true",
                   help="overwrite an existing blind_verdict.md")
    k.set_defaults(fn=cmd_blind_kit)

    args = ap.parse_args()
    return int(args.fn(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
