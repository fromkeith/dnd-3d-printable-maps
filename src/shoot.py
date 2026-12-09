#!/usr/bin/env python3
"""Headless multi-angle renders of the Three.js viewer, so you can actually LOOK
at the geometry. Numeric / watertight checks miss visual bugs (wrong orientation,
collisions, parts floating, things poking through). View the PNGs before reporting done.

    python3 shoot.py [model.glb|part.stl] [tag] [port]

Writes .claude/renders/<tag>_<view>.png for a set of camera angles (including BOTTOM,
which has caught bugs every other angle missed) plus two section cuts, a macro close-up,
a raking-light relief pass, a silhouette pass, and a 25.4 mm scale cube. Also writes
<tag>_contact.png (all views, labelled) and small/<tag>_<view>.png (downscaled, safe to
read inline). All renders land in .claude/renders/ (created if missing) so they NEVER
pollute the project root, gitignore that one dir.

Environment knobs:
    SHOOT_TARGET=wall_mossy   frame (and optionally isolate) one part
    SHOOT_ISOLATE=1           hide every other part so the target reads alone
    SHOOT_METRICS=1           also write m_iso/m_macro/m_top on a flat magenta
                              field (maskable; used by src/verify_nature.py)
    SHOOT_NOSHADOW=1          disable the key shadow for diagnosis
    SHOOT_NOAO=1              disable GTAO for diagnosis
    SHOOT_BEAUTY=1            enable the Phase-5 procedural surface-detail pass
    SHOOT_PORT=...            override the auto-derived server port

Requires `python3 serve.py` running in another shell. With no port argument, uses the same
per-project port serve.py derives, and VERIFIES via /__project__ that the server belongs to
THIS project (a stale serve.py from another project on the same port silently renders the
wrong model, this has burned three projects).
"""
import os
import sys
import zlib
import urllib.request

from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE) if os.path.basename(HERE) in ("src", "scripts", "tools") else HERE
PROJECT = os.path.basename(ROOT)


def project_port(name: str) -> int:
    return 8100 + (zlib.crc32(name.encode()) % 700)


model = sys.argv[1] if len(sys.argv) > 1 else "assembly.glb"
tag   = sys.argv[2] if len(sys.argv) > 2 else "shot"
port  = (sys.argv[3] if len(sys.argv) > 3
         else os.environ.get("SHOOT_PORT") or str(project_port(PROJECT)))
TARGET  = os.environ.get("SHOOT_TARGET", "").strip()
ISOLATE = os.environ.get("SHOOT_ISOLATE", "0").lower() not in ("", "0", "false", "no")
NOSHADOW = os.environ.get("SHOOT_NOSHADOW", "0").lower() not in ("", "0", "false", "no")
NOAO     = os.environ.get("SHOOT_NOAO", "0").lower() not in ("", "0", "false", "no")
METRICS  = os.environ.get("SHOOT_METRICS", "0").lower() not in ("", "0", "false", "no")
METRICS_ONLY = os.environ.get("SHOOT_ONLY_METRICS", "0").lower() not in ("", "0", "false", "no")
BEAUTY   = os.environ.get("SHOOT_BEAUTY", "0").lower() not in ("", "0", "false", "no")

# Refuse to render another project's server. Old serve.py versions lack /__project__;
# warn but continue for those.
try:
    served = urllib.request.urlopen(
        f"http://localhost:{port}/__project__", timeout=3).read().decode().strip()
    if served != PROJECT:
        sys.exit(f"ABORT: port {port} is serving project '{served}', not '{PROJECT}'. "
                 f"Kill it (pkill -f serve.py) and restart this project's serve.py.")
except SystemExit:
    raise
except Exception:
    print(f"warning: could not verify server identity on port {port} "
          f"(old serve.py or server down); renders may be from the wrong project")

RENDER_DIR = os.path.join(".claude", "renders")          # always here -> easy to gitignore, no clutter
SMALL_DIR = os.path.join(RENDER_DIR, "small")
os.makedirs(SMALL_DIR, exist_ok=True)

is_stl = model.lower().endswith(".stl")
viewer = "viewer_stl.html" if is_stl else "viewer_glb.html"
param  = "file" if is_stl else "m"
URL = f"http://localhost:{port}/{viewer}?{param}={model}"

# name, azimuth_deg, elevation_deg, zoom_mult, section?, cut_frac 0..1, rake?, silhouette?
VIEWS = [
    dict(name="iso",        az=35,  el=25,  zoom=2.90),
    dict(name="front",      az=0,   el=8,   zoom=2.90),
    dict(name="side",       az=90,  el=8,   zoom=2.90),
    dict(name="top",        az=0,   el=89,  zoom=2.90),
    dict(name="bottom",     az=0,   el=-89, zoom=2.90),   # bed-facing bugs hide elsewhere
    dict(name="sec_mid",    az=90,  el=0,   zoom=2.70, section=True, cut=0.50),
    dict(name="sec_iso",    az=35,  el=20,  zoom=2.70, section=True, cut=0.50),
    dict(name="macro",      az=35,  el=18,  zoom=0.55),   # close 3/4; target-aware below
    dict(name="rake",       az=35,  el=6,   zoom=2.50, rake=True),
    dict(name="silhouette", az=90,  el=4,   zoom=2.70, silhouette=True),
]

# Paired with the normal views but on a flat magenta field, so verify_nature.py can
# build a trustworthy foreground mask (none of the model palette is magenta) and
# compute colour/texture metrics on the same camera.
METRIC_VIEWS = [
    dict(name="m_iso",   az=35, el=25, zoom=2.90, metrics=True),
    dict(name="m_macro", az=35, el=18, zoom=1.00, metrics=True),
    dict(name="m_top",   az=0,  el=89, zoom=2.90, metrics=True),
]

msgs = []
with sync_playwright() as p:
    b = p.chromium.launch(args=[
        "--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader",
        "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"])
    _vw, _vh, _dsf = (900, 700, 1) if METRICS_ONLY else (1100, 850, 2)
    pg = b.new_page(viewport={"width": _vw, "height": _vh}, device_scale_factor=_dsf)
    pg.on("console",   lambda m: msgs.append(f"[{m.type}] {m.text}"))
    pg.on("pageerror", lambda e: msgs.append(f"[pageerror] {e}"))
    pg.goto(URL, wait_until="load", timeout=60000)
    try:
        pg.wait_for_function("window.__ready === true", timeout=20000)
    except Exception:
        pass
    if BEAUTY and not METRICS:
        try:
            pg.evaluate("() => { if (window._detail) window._detail(true); }")
            pg.wait_for_timeout(600)                       # compile the detail shader
        except Exception:
            pass
    pg.wait_for_timeout(400 if METRICS_ONLY else 1500)     # let render settle

    # --- one-time setup: opaque, AO on, scale reference, optional isolation -------------
    pg.evaluate("""({target, isolate, noshadow, noao}) => {
      const T = window.THREE, s = window._scene;

      // verification renders must be solid: kill the HUD's default 50% ghost
      const op = document.getElementById('opacity');
      if (op) { op.value = 0; op.dispatchEvent(new Event('input')); }
      const ao = document.getElementById('t_ao');
      if (ao && !ao.checked) { ao.checked = true; ao.dispatchEvent(new Event('change')); }

      // the HUD is for the human; it must never cover a verification render
      const hud = document.getElementById('hud'); if (hud) hud.style.display = 'none';
      const ht = document.getElementById('hudtoggle'); if (ht) ht.style.display = 'none';

      // STL viewer has no _modelBox; derive one from the meshes (grids are Lines, excluded)
      if (!window._modelBox) {
        const b = new T.Box3(); let any = false;
        s.traverse(o => { if (o.isMesh) { b.expandByObject(o); any = true; } });
        if (any) window._modelBox = b;
      }

      // 25.4 mm (1 in) scale cube, on the ground, just outside the model's min corner
      if (!window._scaleRef) {
        const g = new T.Group(); g.name = '__scale_ref';
        const geo = new T.BoxGeometry(25.4, 25.4, 25.4);
        const cube = new T.Mesh(geo, new T.MeshStandardMaterial(
          {color: 0xd9d3c5, roughness: 0.9, metalness: 0.0}));
        cube.position.z = 12.7; cube.castShadow = cube.receiveShadow = true;
        g.add(cube);
        const edge = new T.LineSegments(
          new T.EdgesGeometry(geo),
          new T.LineBasicMaterial({color: 0x2a2a2a}));
        edge.position.z = 12.7; g.add(edge);

        const cv = document.createElement('canvas');
        cv.width = 512; cv.height = 96;
        const ctx = cv.getContext('2d');
        ctx.fillStyle = 'rgba(15,18,22,0.86)';
        if (ctx.roundRect) ctx.roundRect(0, 0, 512, 96, 18); else ctx.fillRect(0, 0, 512, 96);
        ctx.fill();
        ctx.fillStyle = '#e9edf1';
        ctx.font = '600 44px ui-monospace, Consolas, monospace';
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText('25.4 mm (1 in)', 256, 50);
        const tex = new T.CanvasTexture(cv);
        tex.colorSpace = T.SRGBColorSpace;
        const sp = new T.Sprite(new T.SpriteMaterial(
          {map: tex, transparent: true, depthTest: false}));
        sp.scale.set(32, 6.0, 1); sp.position.set(0, 0, 29); g.add(sp);
        g.userData.label = sp;
        s.add(g); window._scaleRef = g;
      }
      const mb = window._modelBox ||
        new T.Box3(new T.Vector3(-50, -50, 0), new T.Vector3(50, 50, 50));
      // back-left of the model: visible in iso/top/side, far enough not to dominate
      // front/rake views (it is a 1-inch object, it should read as a scale cue only)
      window._scaleRef.position.set(mb.min.x - 32, mb.max.y + 32, 0);
      window._scaleRef.visible = !target;

      if (isolate && target && window._groups) {
        for (const [n, g] of Object.entries(window._groups)) {
          g.meshes.forEach(o => { o.visible = (n === target); });
        }
      }
      if (noshadow && window._lights) window._lights.key.castShadow = false;
      window._noao = !!noao;
    }""", {"target": TARGET, "isolate": ISOLATE, "noshadow": NOSHADOW, "noao": NOAO})

    render_views = (METRIC_VIEWS if METRICS_ONLY
                    else VIEWS + (METRIC_VIEWS if METRICS else []))
    for v in render_views:
        pg.evaluate("""(v) => {
          const T = window.THREE, s = window._scene;
          const c = window._controls, cam = window._cam;
          const renderer = window._renderer;

          // frame: target part if requested, else the tight model box; include the scale cube
          let box = (window._modelBox || new T.Box3().setFromObject(s)).clone();
          if (v.target && window._groups && window._groups[v.target]) {
            box = new T.Box3();
            window._groups[v.target].meshes.forEach(o => box.expandByObject(o));
          } else if (!v.metrics && v.name !== 'macro' && window._scaleRef && window._scaleRef.visible) {
            const sc = new T.Box3(
              new T.Vector3(-12.7, -12.7, 0),
              new T.Vector3(12.7, 12.7, 25.4));
            sc.translate(window._scaleRef.position);
            box.union(sc);
          }
          // section cuts follow the isolated target, not the whole-model bbox
          window._sectionBox = (v.target && window._groups && window._groups[v.target])
            ? box.clone() : null;
          const ctr = box.getCenter(new T.Vector3());
          const r = box.getSize(new T.Vector3()).length() / 2;
          const zoom = (v.name === 'macro' && v.target) ? 1.45 : v.zoom;
          const a = v.az * Math.PI / 180, e = v.el * Math.PI / 180, R = r * zoom;
          cam.position.set(
            ctr.x + R * Math.cos(e) * Math.sin(a),
            ctr.y - R * Math.cos(e) * Math.cos(a),
            ctr.z + R * Math.sin(e));
          c.target.copy(ctr); c.update();

          // keep the key aimed at what we frame; raking pass drops it near the horizon
          if (window._lights) {
            const k = window._lights.key;
            k.target.position.copy(ctr); k.target.updateMatrixWorld();
            if (v.rake) {
              k.position.copy(ctr).add(
                new T.Vector3(-0.92, -0.28, 0.14).normalize().multiplyScalar(r * 4.0));
            } else if (window._keyHome) {
              k.position.copy(window._keyHome);
            }
          }

          // silhouette pass: dark form on a light field, no grid/ground/decals.
          // GTAO renders its own normal pass and clears scene.overrideMaterial, so
          // disable it for this one view or the silhouette comes back as a lit render.
          // the macro is a detail shot: hide the 1-inch cube so it cannot dominate
          if (window._scaleRef) window._scaleRef.visible = !v.target && v.name !== 'macro';

          const flat = v.silhouette || v.name === 'bottom';
          if (v.metrics) {
            // flat magenta field: verify_nature.py samples a corner for the background
            // colour, then masks everything that differs. No grid/ground/scale/decal.
            if (window._grid) window._grid.visible = false;
            if (window._ground) window._ground.visible = false;
            if (window._contact) window._contact.visible = false;
            if (window._scaleRef) window._scaleRef.visible = false;
            if (window._gtao) window._gtao.enabled = !window._noao;
            s.overrideMaterial = null;
            if (window._sceneBg) s.background = new T.Color(0xff00ff);
            if (renderer) renderer.setClearColor(0xff00ff, 1);
            document.body.style.background = '#ff00ff';
          } else if (flat) {
            if (window._grid) window._grid.visible = false;
            if (window._ground) window._ground.visible = false;
            if (window._contact) window._contact.visible = false;
            if (window._scaleRef && window._scaleRef.userData.label) {
              window._scaleRef.userData.label.visible = false;
            }
            if (window._gtao) window._gtao.enabled = false;
            s.overrideMaterial = v.silhouette
              ? new T.MeshBasicMaterial({color: 0x2b2b2b}) : null;
            if (v.silhouette && window._sceneBg) s.background = new T.Color(0xe9e5dc);
            if (renderer) renderer.setClearColor(v.silhouette ? 0xe9e5dc : 0x000000, v.silhouette ? 1 : 0);
            document.body.style.background = v.silhouette ? '#e9e5dc' : '';
          } else {
            if (window._grid) window._grid.visible = true;
            if (window._ground) window._ground.visible = true;
            if (window._contact) window._contact.visible = true;
            if (window._scaleRef && window._scaleRef.userData.label) {
              window._scaleRef.userData.label.visible = true;
            }
            if (window._gtao) window._gtao.enabled = !window._noao;
            s.overrideMaterial = null;
            s.background = window._sceneBg || null;
            if (renderer) renderer.setClearColor(0x000000, 0);
            document.body.style.background = '';
          }

          // section cut (viewer_glb only)
          const sb = document.getElementById('t_section');
          if (sb) {
            if (sb.checked !== v.section) {
              sb.checked = v.section; sb.dispatchEvent(new Event('change'));
            }
            const cs = document.getElementById('cut');
            if (cs && v.section) { cs.value = v.cut; cs.dispatchEvent(new Event('input')); }
          }
        }""", dict(v, target=TARGET))
        pg.wait_for_timeout(220 if METRICS_ONLY else 450)
        out = os.path.join(RENDER_DIR, f"{tag}_{v['name']}.png")
        pg.screenshot(path=out, timeout=60000)
        print("wrote", out)
    b.close()

# ---- contact sheet + inline-safe downscales (2200 px renders blow the inline cap) ----
shots = [os.path.join(RENDER_DIR, f"{tag}_{v['name']}.png") for v in VIEWS]
shots = [p for p in shots if os.path.exists(p)]
if shots:
    cols, tw, th, pad, head = 3, 620, 479, 8, 40
    rows = (len(shots) + cols - 1) // cols
    W = cols * tw + (cols + 1) * pad
    H = head + rows * th + (rows + 1) * pad
    sheet = Image.new("RGB", (W, H), (18, 20, 24))
    draw = ImageDraw.Draw(sheet)
    draw.text((pad, 12), f"{model}  |  {tag}  |  {len(shots)} views", fill=(220, 226, 232))
    for i, path in enumerate(shots):
        im = Image.open(path).convert("RGB")
        im.save(os.path.join(SMALL_DIR, os.path.basename(path)), quality=92)
        im = im.resize((tw, th), Image.LANCZOS)
        x = pad + (i % cols) * (tw + pad)
        y = head + pad + (i // cols) * (th + pad)
        sheet.paste(im, (x, y))
        label = os.path.splitext(os.path.basename(path))[0]
        draw.rectangle([x, y, x + 190, y + 18], fill=(10, 12, 15))
        draw.text((x + 5, y + 3), label, fill=(230, 235, 240))
    sheet_path = os.path.join(RENDER_DIR, f"{tag}_contact.png")
    sheet.save(sheet_path)
    print("wrote", sheet_path, f"({W}x{H})")

if msgs:
    print("\n--- console ---")
    for m in msgs[-20:]:
        print(m)


