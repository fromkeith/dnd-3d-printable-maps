#!/usr/bin/env python3
"""Per-part screenshots for the theme sets (sets/<set>/img/<part>.png).

Renders each set GLB in the live viewer (web/viewer_glb.html), isolates one
member at a time by its node name, frames it, and writes a downscaled PNG. Also
writes the set thumbnails used by the generated landing page (web/sets/<set>.png)
and a labelled contact sheet under tmp/set_shots/ so a human can check them all.

    .venv\\Scripts\\python.exe src\\serve.py          # in another shell
    .venv\\Scripts\\python.exe src\\shoot_sets.py

Requires a fresh `src/build.py` (it reads the generated web/sets.json). Renders
land in tmp/sets_shots/ at 2x; only the downscaled images are copied into
sets/<set>/img/, because a 2200 px render blows the inline image limit.
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")
SETS_DIR = os.path.join(ROOT, "sets")
TMP = os.path.join(ROOT, "tmp", "sets_shots")
SHOT_W, SHOT_H = 900, 720

# solid render, AO on, HUD out of the way, no grid / contact decal
SETUP_JS = """() => {
  const op = document.getElementById('opacity');
  if (op) { op.value = 0; op.dispatchEvent(new Event('input')); }
  const ao = document.getElementById('t_ao');
  if (ao && !ao.checked) { ao.checked = true; ao.dispatchEvent(new Event('change')); }
  for (const id of ['hud', 'hudtoggle']) {
    const e = document.getElementById(id); if (e) e.style.display = 'none';
  }
  if (window._grid) window._grid.visible = false;
  if (window._contact) window._contact.visible = false;
}"""

# one whole-model thumbnail: frame the tight box, show everything
THUMB_JS = """() => {
  const T = window.THREE, s = window._scene, cam = window._cam;
  s.traverse(o => { if (o.isMesh) o.visible = true; });
  const box = window._modelBox.clone();
  const ctr = box.getCenter(new T.Vector3());
  const sz = box.getSize(new T.Vector3());
  const r = Math.max(sz.length() / 2, 1.0);
  const az = 35 * Math.PI / 180, el = 30 * Math.PI / 180;
  const dir = new T.Vector3(Math.cos(el) * Math.sin(az),
                            -Math.cos(el) * Math.cos(az),
                            Math.sin(el)).normalize();
  // project the box corners and shrink the camera distance until the whole
  // catalogue sits inside 80% of the frame (a bounding sphere is too loose for
  // a flat shelf grid: it leaves the card thumbnail half empty).
  const pts = [];
  for (const x of [box.min.x, box.max.x])
    for (const y of [box.min.y, box.max.y])
      for (const z of [box.min.z, box.max.z]) pts.push(new T.Vector3(x, y, z));
  let d = r * 4;
  for (let i = 0; i < 4; i++) {
    cam.position.copy(ctr).addScaledVector(dir, d);
    cam.lookAt(ctr); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
    let m = 0;
    for (const p of pts) {
      const v = p.clone().project(cam);
      m = Math.max(m, Math.abs(v.x), Math.abs(v.y));
    }
    if (m > 0) d *= m / 0.80;
  }
  cam.position.copy(ctr).addScaledVector(dir, d);
  window._controls.target.copy(ctr); window._controls.update();
  if (window._lights) {
    const k = window._lights.key;
    k.target.position.copy(ctr); k.target.updateMatrixWorld();
    if (window._keyHome) k.position.copy(window._keyHome);
  }
}"""

# Parts whose functional/decorated face points the other way (+Y). The generic
# 3/4 view looks at -Y, which is the room face of a wall surface; the hearth is
# authored opening to +Y, so it needs the mirrored view to read as a fireplace.
VIEW_AZ = {"fireplace": 205.0}
VIEW_EL = {"fireplace": 6.0}

# isolate one node, frame it, aim the key light at it
ISOLATE_JS = """(opts) => {
  const T = window.THREE;
  const name = opts.name;
  const g = window._groups && window._groups[name];
  if (!g) return false;
  for (const gr of Object.values(window._groups)) {
    gr.meshes.forEach(o => o.visible = false);
  }
  g.meshes.forEach(o => o.visible = true);
  const box = new T.Box3();
  g.meshes.forEach(o => box.expandByObject(o));
  const ctr = box.getCenter(new T.Vector3());
  const r = Math.max(box.getSize(new T.Vector3()).length() / 2, 1.0);
  const az = opts.az * Math.PI / 180, el = opts.el * Math.PI / 180;
  const R = r * 2.55;
  const cam = window._cam;
  cam.position.set(ctr.x + R * Math.cos(el) * Math.sin(az),
                   ctr.y - R * Math.cos(el) * Math.cos(az),
                   ctr.z + R * Math.sin(el));
  window._controls.target.copy(ctr); window._controls.update();
  if (window._lights) {
    const k = window._lights.key;
    k.target.position.copy(ctr); k.target.updateMatrixWorld();
    k.position.copy(ctr).add(new T.Vector3(0.55, -0.70, 0.85)
      .normalize().multiplyScalar(r * 4 + 30));
  }
  return true;
}"""


def project_port(name):
    import zlib
    return 8100 + (zlib.crc32(name.encode()) % 700)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="one set name")
    ap.add_argument("--thumbs", action="store_true", help="only the set thumbnails")
    ap.add_argument("--width", type=int, default=512, help="committed image width")
    args = ap.parse_args()

    port = int(os.environ.get("SHOOT_PORT") or project_port(os.path.basename(ROOT)))
    registry = json.load(open(os.path.join(WEB, "sets.json"), encoding="utf-8"))
    order = [s for s in registry["sets"] if not args.only or s == args.only]
    if not order:
        sys.exit(f"no set matched --only {args.only!r}")

    os.makedirs(TMP, exist_ok=True)
    os.makedirs(os.path.join(WEB, "sets"), exist_ok=True)

    from playwright.sync_api import sync_playwright

    msgs = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=[
            "--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader",
            "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
        pg = b.new_page(viewport={"width": SHOT_W, "height": SHOT_H},
                        device_scale_factor=2)
        pg.on("console", lambda m: msgs.append(f"[{m.type}] {m.text}"))
        pg.on("pageerror", lambda e: msgs.append(f"[pageerror] {e}"))

        for setname in order:
            names = [m["name"] for m in registry["sets"][setname]["members"]]
            raw_dir = os.path.join(TMP, setname)
            img_dir = os.path.join(SETS_DIR, setname, "img")
            os.makedirs(raw_dir, exist_ok=True)
            os.makedirs(img_dir, exist_ok=True)

            pg.goto(f"http://localhost:{port}/viewer_glb.html?m={setname}.glb",
                    wait_until="load", timeout=60000)
            try:
                pg.wait_for_function("window.__ready === true", timeout=30000)
            except Exception:
                sys.exit(f"viewer for {setname}.glb never became ready "
                         f"(is serve.py running on {port}?)")
            pg.wait_for_timeout(1200)

            pg.evaluate(SETUP_JS)
            pg.evaluate(THUMB_JS)
            pg.wait_for_timeout(400)
            thumb = os.path.join(raw_dir, "_thumb.png")
            pg.screenshot(path=thumb, timeout=60000)
            _downscale(thumb, os.path.join(WEB, "sets", f"{setname}.png"), 720)
            if args.thumbs:
                print(f"  {setname}: web/sets/{setname}.png")
                continue

            for name in names:
                ok = False
                for _attempt in range(6):
                    # another agent's rebuild can make the viewer auto-reload
                    pg.evaluate(SETUP_JS)
                    ok = pg.evaluate(ISOLATE_JS,
                                     {"name": name, "az": VIEW_AZ.get(name, 35.0), "el": VIEW_EL.get(name, 24.0)})
                    if ok:
                        break
                    pg.wait_for_timeout(700)
                if not ok:
                    sys.exit(f"{setname}: node {name!r} never appeared in the GLB")
                pg.wait_for_timeout(220)
                raw = os.path.join(raw_dir, f"{name}.png")
                pg.screenshot(path=raw, timeout=60000)
                out = os.path.join(img_dir, f"{name}.png")
                _downscale(raw, out, args.width)
                print(f"  {setname}/{name}: {os.path.relpath(out, ROOT)}")

            _contact_sheet(setname, names,
                           os.path.join(TMP, f"{setname}_contact.png"), img_dir)
        b.close()

    errs = [m for m in msgs if m.startswith("[pageerror]")]
    if errs:
        print("\npage errors:")
        print("\n".join(errs))
    print("done - read tmp/sets_shots/<set>_contact.png before committing")


def _downscale(src, dst, width):
    im = Image.open(src).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im.save(dst, optimize=True)


def _contact_sheet(setname, names, dst, img_dir):
    tw = 240
    ims = []
    for n in names:
        p = os.path.join(img_dir, f"{n}.png")
        if os.path.exists(p):
            im = Image.open(p).convert("RGB")
            ims.append((n, im.resize((tw, round(im.height * tw / im.width)),
                                     Image.LANCZOS)))
    if not ims:
        return
    th = max(i.height for _n, i in ims) + 22
    cols = 8
    rows = (len(ims) + cols - 1) // cols
    pad = 8
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad) + pad + 26),
                      (18, 20, 24))
    draw = ImageDraw.Draw(sheet)
    draw.text((pad, 8), f"{setname}: {len(ims)} parts (isolated renders of "
                        f"web/{setname}.glb)", fill=(225, 231, 238))
    for i, (name, im) in enumerate(ims):
        r, c = divmod(i, cols)
        x = pad + c * (tw + pad)
        y = 26 + pad + r * (th + pad)
        sheet.paste(im, (x, y))
        draw.text((x, y + im.height + 3), name, fill=(170, 180, 192))
    sheet.save(dst)
    print(f"  contact {os.path.relpath(dst, ROOT)}")


if __name__ == "__main__":
    main()
