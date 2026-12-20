"""Render a plate with the HTML5-canvas Voronoi concept painter.

The painter (``canvas/voronoi.html``) is interactive in a browser and exposes
``renderFromDataURL`` for headless use. This driver loads it in the project's
Playwright Chromium, hands it an image as a data URL, and screenshots the
canvas at its natural pixel size.

    python sets/nature2/src/render_concept.py \
        --img docs/reference/nature2/refs/fallen_log.jpg \
        --out tmp/nature2/concept_samples/fallen_log.png \
        --cell 12 --edge 0.6 --seed 7

Scratch output goes to ``tmp/`` (project rule). Promote a plate into
``docs/reference/nature2/concept/`` only after looking at it.
"""

from __future__ import annotations

import argparse
import base64
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
PAGE = os.path.join(ROOT, "sets", "nature2", "src", "canvas", "voronoi.html")


def _data_url(path: str) -> str:
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    mime = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png",
            "webp": "webp"}.get(ext, "jpeg")
    with open(path, "rb") as fh:
        return f"data:image/{mime};base64," + base64.b64encode(
            fh.read()).decode("ascii")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--img", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cell", type=float, default=14)
    ap.add_argument("--jitter", type=float, default=0.90)
    ap.add_argument("--edge", type=float, default=0.55)
    ap.add_argument("--infl", type=float, default=0.60)
    ap.add_argument("--sat", type=float, default=1.10)
    ap.add_argument("--grain", type=float, default=0.05)
    ap.add_argument("--post", type=int, default=0)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--lockpal", action="store_true")
    ap.add_argument("--viewport", type=int, default=1200)
    args = ap.parse_args(argv)

    from playwright.sync_api import sync_playwright

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    page_url = "file:///" + PAGE.replace("\\", "/") + "?bare=1"

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(
            viewport={"width": args.viewport, "height": args.viewport},
            device_scale_factor=1)
        page.goto(page_url)
        page.wait_for_function("window.__ready === true", timeout=20000)
        meta = page.evaluate(
            """([src, opts]) => window.renderFromDataURL(src, opts)""",
            [_data_url(os.path.join(ROOT, args.img)
                       if not os.path.isabs(args.img) else args.img), {
                "cell": args.cell, "jitter": args.jitter,
                "edge": args.edge, "infl": args.infl, "sat": args.sat,
                "grain": args.grain, "post": args.post, "seed": args.seed,
                "lockpal": args.lockpal,
            }])
        page.wait_for_function("window.__done === true", timeout=60000)
        page.locator("#c").screenshot(path=out)
        browser.close()

    print(f"{os.path.relpath(out, ROOT)}  {meta['W']}x{meta['H']}  "
          f"cells {meta['cols']}x{meta['rows']}  seed {args.seed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
