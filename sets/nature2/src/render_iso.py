"""Render an isometric round-2 floor concept plate with the canvas painter.

Loads ``canvas/iso.html`` in Playwright Chromium and screenshots the canvas.
Shapes: floor_grass, floor_dirt, floor_meadow (variants 0..2 each).

    python sets/nature2/src/render_iso.py --shape floor_grass \
        --variant 0 --out tmp/nature2/iso_concept/iso_floor_grass_v0.png
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
PAGE = os.path.join(ROOT, "sets", "nature2", "src", "canvas", "iso.html")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--shape", required=True,
                    choices=["floor_grass", "floor_dirt", "floor_meadow"])
    ap.add_argument("--variant", type=int, default=0)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    from playwright.sync_api import sync_playwright

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    page_url = "file:///" + PAGE.replace("\\", "/") + "?bare=1"

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1040, "height": 800},
                                device_scale_factor=1)
        page.goto(page_url)
        page.wait_for_function("window.__ready === true", timeout=20000)
        meta = page.evaluate(
            """([name, opts]) => window.renderIso(name, opts)""",
            [args.shape, {"variant": args.variant, "seed": args.seed}])
        page.wait_for_function("window.__done === true", timeout=30000)
        page.locator("#c").screenshot(path=out)
        browser.close()

    label = str(meta.get("label", "")).encode("ascii", "replace").decode("ascii")
    print(f"{os.path.relpath(out, ROOT)}  {args.shape}  v{args.variant}  {label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
