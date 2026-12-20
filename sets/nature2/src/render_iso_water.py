"""Render an isometric water-family concept plate (round 4: water/pond/riverbank).

Loads ``canvas/iso_water.html`` in Playwright Chromium and screenshots the canvas.
Shapes: floor_water, floor_pond, floor_riverbank (variants 0..1 each).
Add --clay for the neutral-clay form plate and --macro for a top-down print-scale
surface swatch (the pattern proof).

    python sets/nature2/src/render_iso_water.py --shape floor_water \
        --variant 0 --out tmp/nature2/iso_water/iso_floor_water_v0.png
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
PAGE = os.path.join(ROOT, "sets", "nature2", "src", "canvas", "iso_water.html")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--shape", required=True,
                    choices=["floor_water", "floor_pond", "floor_riverbank"])
    ap.add_argument("--variant", type=int, default=0)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--clay", action="store_true")
    ap.add_argument("--macro", action="store_true")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    from playwright.sync_api import sync_playwright

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    query = "?bare=1" + ("&clay=1" if args.clay else "")
    page_url = "file:///" + PAGE.replace("\\", "/") + query

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1040, "height": 800},
                                device_scale_factor=1)
        page.goto(page_url)
        page.wait_for_function("window.__ready === true", timeout=20000)
        meta = page.evaluate(
            """([name, opts]) => window.renderIso(name, opts)""",
            [args.shape, {"variant": args.variant, "seed": args.seed,
                          "macro": args.macro}])
        page.wait_for_function("window.__done === true", timeout=30000)
        page.locator("#c").screenshot(path=out)
        browser.close()

    label = str(meta.get("label", "macro")).encode("ascii", "replace").decode("ascii")
    print(f"{os.path.relpath(out, ROOT)}  {args.shape}  v{args.variant}  "
          f"{'clay ' if args.clay else ''}{'macro ' if args.macro else ''}{label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
