"""Render a faceted shape plate with the canvas concept tool.

Loads ``canvas/facet.html`` in Playwright Chromium and screenshots the canvas.
The shape is a code-defined silhouette, so the plate is invented form with a
faceted/painted treatment - not a photo filter.

    python sets/nature2/src/render_shape.py --shape tree \
        --out tmp/nature2/concept_samples/tree.png --cell 13 --steps 5
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
PAGE = os.path.join(ROOT, "sets", "nature2", "src", "canvas", "facet.html")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--shape", required=True,
                    choices=["tree", "bush", "log", "boulder", "mushroom",
                             "fern", "floor_litter", "floor_moss", "floor_path",
                             "floor_roots", "floor_grass", "floor_dirt",
                             "floor_meadow", "wall_boulder", "wall_log",
                             "wall_brush"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--cell", type=float, default=14)
    ap.add_argument("--light", type=float, default=-38)
    ap.add_argument("--steps", type=int, default=5)
    ap.add_argument("--jitter", type=float, default=0.90)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--variant", type=int, default=0)
    ap.add_argument("--size", type=int, default=760)
    ap.add_argument("--width", type=int, default=0,
                    help="override canvas width (walls default to 1200)")
    ap.add_argument("--height", type=int, default=0,
                    help="override canvas height (walls default to 340)")
    ap.add_argument("--viewport", type=int, default=900)
    args = ap.parse_args(argv)

    from playwright.sync_api import sync_playwright

    wall = args.shape.startswith("wall_")
    w = args.width or (1200 if wall else args.size)
    h = args.height or (340 if wall else args.size)
    viewport = max(args.viewport, w + 120, h + 120)

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    page_url = "file:///" + PAGE.replace("\\", "/") + "?bare=1"

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(
            viewport={"width": viewport, "height": viewport},
            device_scale_factor=1)
        page.goto(page_url)
        page.wait_for_function("window.__ready === true", timeout=20000)
        meta = page.evaluate(
            """([name, opts]) => window.renderShape(name, opts)""",
            [args.shape, {
                "cell": args.cell, "light": args.light, "steps": args.steps,
                "jitter": args.jitter, "seed": args.seed,
                "variant": args.variant,
                "w": w, "h": h,
            }])
        page.wait_for_function("window.__done === true", timeout=60000)
        page.locator("#c").screenshot(path=out)
        browser.close()

    print(f"{os.path.relpath(out, ROOT)}  {args.shape}  "
          f"{meta['W']}x{meta['H']}  cells {meta['cols']}x{meta['rows']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
