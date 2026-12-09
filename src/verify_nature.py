#!/usr/bin/env python3
"""Phase 4 verifier: geometry gates + image metrics + rubric + coaching.

One command runs the render set (when needed), measures the as-built mesh and the
renders, scores the result against the nature rubric, writes a report, and appends
a ledger entry. It is deliberately conservative: hard geometry failures and empty
renders fail; aesthetic scores are advisory unless --strict is passed.

    python src/verify_nature.py assembly.glb verify --shoot
    python src/verify_nature.py parts.glb mossy --target wall_mossy --isolate \
        --material moss --shoot

Outputs:
    tmp/verify/<tag>/report.json
    tmp/verify/<tag>/report.md
    tmp/verify/<tag>/contact.png      (copy; source in .claude/renders/)
    tmp/verify/<tag>/m_*.png          (copies)
    tmp/verify/ledger.jsonl           (append-only run history)

The authoritative loop / rubric / critique prompt lives in docs/AGENT-LOOP.md
and docs/NATURE-RENDERING.md. This script is the deterministic half.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import shutil
import subprocess
import sys
import urllib.request
import zlib
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = HERE
RENDER = ROOT / ".claude" / "renders"
VERIFY = ROOT / "tmp" / "verify"
PALETTE_JSON = ROOT / "docs" / "reference" / "nature" / "palette.json"

# ---- tunable rubric thresholds (report them so a run is self-explanatory) ----------
TH = {
    "coverage_min": 0.05,
    "coverage_max": 0.85,
    "silhouette_complexity_good": 1.60,
    "silhouette_complexity_ok": 1.05,
    "edge_frac_good": 0.22,
    "edge_frac_ok": 0.10,
    "detail_ratio_good": 1.0,
    "colorfulness_good": 0.07,
    "colorfulness_ok": 0.035,
    "delta_e_good": 16.0,
    "delta_e_ok": 28.0,
    "periodicity_good": 0.55,
    "periodicity_ok": 0.75,
    "ref_ssim_good": 0.75,
    "ref_ssim_ok": 0.55,
    "overhang_max": 0.05,
    "bed_contact_min": 0.01,
    "thickness_min": 0.6,
    "rubric_pass_ratio": 0.70,
}


# --------------------------------------------------------------------------- utils
def project_port(name: str) -> int:
    return 8100 + (zlib.crc32(name.encode()) % 700)


def resolverel(p: str | Path) -> Path:
    p = Path(p)
    return p if p.is_absolute() else (ROOT / p)


def model_path_for(model: str) -> Path:
    """GLB/STL files are served from web/; an STL may also be passed directly."""
    p = Path(model)
    if p.exists():
        return p
    return ROOT / "web" / model


def hex_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def srgb_to_linear(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """sRGB 0..1 -> CIE Lab D65. rgb can be (...,3)."""
    lin = srgb_to_linear(np.clip(rgb, 0.0, 1.0))
    m = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = lin @ m.T
    xyz /= np.array([0.95047, 1.00000, 1.08883])
    f = lambda t: np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16.0 / 116.0)
    fx, fy, fz = f(xyz[..., 0]), f(xyz[..., 1]), f(xyz[..., 2])
    return np.stack([116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)], axis=-1)


# --------------------------------------------------------------------- geometry
def overhang_fraction(mesh: trimesh.Trimesh, limit_deg: float = 45.0) -> float:
    if mesh.faces is None or len(mesh.faces) == 0:
        return 0.0
    zmin = float(mesh.bounds[0][2])
    centers = np.asarray(mesh.triangles_center)
    nz = np.asarray(mesh.face_normals)[:, 2]
    area = np.asarray(mesh.area_faces)
    tot = float(area.sum()) or 1e-9
    # the bed-facing bottom is contact, not an overhang
    sel = (nz < -math.cos(math.radians(limit_deg))) & (centers[:, 2] > zmin + 0.5)
    return float(area[sel].sum() / tot)


def bed_contact_fraction(mesh: trimesh.Trimesh) -> float:
    if mesh.faces is None or len(mesh.faces) == 0:
        return 0.0
    zmin = float(mesh.bounds[0][2])
    centers = np.asarray(mesh.triangles_center)
    nz = np.asarray(mesh.face_normals)[:, 2]
    area = np.asarray(mesh.area_faces)
    tot = float(area.sum()) or 1e-9
    sel = (centers[:, 2] <= zmin + 0.6) & (nz < -0.8)
    return float(area[sel].sum() / tot)


def min_thickness_proxy(mesh: trimesh.Trimesh, pitch: float = 0.5) -> float | None:
    """Voxel EDT proxy: 5th percentile of 2 * distance-to-empty over surface voxels.
    A proxy only; the slice gate (R7.8) remains the authority."""
    try:
        v = mesh.voxelized(pitch).fill()
        mat = np.asarray(v.matrix, dtype=bool)
        if not mat.any():
            return None
        edt = ndimage.distance_transform_edt(mat) * pitch
        surf = mat & ~ndimage.binary_erosion(mat)
        vals = 2.0 * edt[surf]
        return float(np.percentile(vals, 5)) if len(vals) else None
    except Exception:
        return None


def geometry_report(model_path: Path, print_gates: bool, thickness: bool) -> dict:
    if model_path.suffix.lower() in (".stl", ".obj", ".ply", ".off"):
        loaded = trimesh.load(str(model_path), force="mesh")
    else:
        loaded = trimesh.load(str(model_path), force="scene")
    if isinstance(loaded, trimesh.Trimesh):
        geoms = {"part": loaded}
        is_scene = False
    else:
        geoms = loaded.geometry
        is_scene = True

    parts = []
    for name, m in geoms.items():
        try:
            bodies = len(m.split(only_watertight=False))
        except Exception:
            bodies = -1
        rec = {
            "name": name,
            "watertight": bool(m.is_watertight),
            "volume": bool(m.is_volume),
            "body_count": int(bodies),
            "triangles": int(len(m.faces) if m.faces is not None else 0),
            "extents_mm": [round(float(x), 2) for x in m.extents],
        }
        if print_gates:
            rec["overhang_frac"] = round(overhang_fraction(m), 4)
            rec["bed_contact_frac"] = round(bed_contact_fraction(m), 4)
        if thickness:
            rec["thickness_proxy_p5_mm"] = (
                None if (t := min_thickness_proxy(m)) is None else round(t, 2)
            )
        parts.append(rec)

    hard_ok = all(p["watertight"] and p["volume"] and p["body_count"] == 1 for p in parts)
    print_ok = None
    if print_gates:
        print_ok = all(
            p.get("overhang_frac", 1.0) <= TH["overhang_max"]
            and p.get("bed_contact_frac", 0.0) >= TH["bed_contact_min"]
            for p in parts
        )
    if thickness:
        th_ok = all(
            (p.get("thickness_proxy_p5_mm") is None
             or p["thickness_proxy_p5_mm"] >= TH["thickness_min"])
            for p in parts
        )
    else:
        th_ok = None

    return {
        "is_scene": is_scene,
        "parts": parts,
        "part_count": len(parts),
        "health": hard_ok,
        "print_gates_evaluated": bool(print_gates),
        "print_pose_note": (
            "GLB scene meshes are in assembly pose; overhang/bed contact are only "
            "trustworthy for a print-orientation STL or a single part."
        ) if is_scene and print_gates else "",
        "print_gates_ok": print_ok,
        "thickness_ok": th_ok,
        "total_triangles": sum(p["triangles"] for p in parts),
    }


# ------------------------------------------------------------------ image metrics
def load_metric_image(path: Path, size=(1100, 850)) -> np.ndarray | None:
    if not path.exists():
        return None
    im = Image.open(path).convert("RGB").resize(size, Image.LANCZOS)
    return np.asarray(im, dtype=np.float64) / 255.0


def background_color(rgb: np.ndarray) -> np.ndarray:
    """Mode of the border pixels: the magenta field is flat, the model may touch an edge."""
    h, w, _ = rgb.shape
    border = np.concatenate([rgb[0, :], rgb[-1, :], rgb[:, 0], rgb[:, -1]], axis=0)
    q = np.round(border * 32.0) / 32.0
    uniq, counts = np.unique(q, axis=0, return_counts=True)
    return uniq[int(counts.argmax())]


def foreground_mask(rgb: np.ndarray, thresh: float = 0.10) -> tuple[np.ndarray, np.ndarray]:
    bg = background_color(rgb)
    # The metrics field is magenta. If the border is not magenta, the model fills
    # the frame (a macro of a long wall/part), so every pixel is foreground.
    if not (bg[0] > 0.5 and bg[2] > 0.5 and bg[1] < 0.70):
        return np.ones(rgb.shape[:2], dtype=bool), bg
    dist = np.linalg.norm(rgb - bg[None, None, :], axis=-1)
    mask = dist > thresh
    # remove single-pixel speckle; keep thin blades and broken edges
    mask = ndimage.binary_opening(mask, structure=np.ones((2, 2)))
    return mask, bg


def silhouette_metrics(mask: np.ndarray) -> dict:
    h, w = mask.shape
    ys, xs = np.where(mask)
    if len(xs) == 0:
        return {"empty": True, "coverage": 0.0, "clipped": False, "complexity": 0.0,
                "bbox": None, "area_px": 0}
    er = ndimage.binary_erosion(mask, iterations=1, border_value=0)
    perimeter = int((mask & ~er).sum())
    area = int(mask.sum())
    complexity = (perimeter * perimeter) / (4.0 * math.pi * max(area, 1))
    return {
        "empty": False,
        "coverage": round(float(area / (h * w)), 4),
        "clipped": bool(xs.min() == 0 or ys.min() == 0 or xs.max() == w - 1 or ys.max() == h - 1),
        "complexity": round(float(complexity), 3),
        "bbox": [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
        "area_px": area,
    }


def texture_metrics(rgb: np.ndarray, mask: np.ndarray) -> dict:
    if not mask.any():
        return {"empty": True}
    gray = rgb.mean(axis=-1)
    gx = ndimage.sobel(gray, axis=1)
    gy = ndimage.sobel(gray, axis=0)
    grad = np.hypot(gx, gy)

    fine = ndimage.laplace(gray)
    coarse = ndimage.laplace(ndimage.gaussian_filter(gray, 2.0))
    e_fine = float(np.mean(fine[mask] ** 2))
    e_coarse = float(np.mean(coarse[mask] ** 2))
    detail_ratio = e_fine / (e_coarse + 1e-9)

    hist = np.histogram(gray[mask], bins=64, range=(0.0, 1.0))[0].astype(np.float64)
    p = hist / max(hist.sum(), 1.0)
    p = p[p > 0]
    entropy = float(-(p * np.log2(p)).sum())

    r = rgb[..., 0][mask]
    g = rgb[..., 1][mask]
    b = rgb[..., 2][mask]
    rg = r - g
    yb = 0.5 * (r + g) - b
    colorfulness = float(np.sqrt(rg.std() ** 2 + yb.std() ** 2)
                         + 0.3 * np.sqrt(rg.mean() ** 2 + yb.mean() ** 2))

    return {
        "empty": False,
        "edge_mean": round(float(grad[mask].mean()), 4),
        "edge_frac": round(float((grad[mask] > 0.12).mean()), 4),
        "detail_ratio": round(detail_ratio, 3),
        "entropy": round(entropy, 3),
        "colorfulness": round(colorfulness, 4),
    }


def palette_metrics(rgb: np.ndarray, mask: np.ndarray, palette: dict | None,
                    expected: str = "auto") -> dict:
    if palette is None:
        return {"evaluated": False, "reason": "no palette.json"}
    idx = np.flatnonzero(mask.ravel())
    if len(idx) == 0:
        return {"evaluated": False, "reason": "empty mask"}
    # cap the sample so a 1.1 k render stays fast
    if len(idx) > 120_000:
        idx = idx[:: max(1, len(idx) // 120_000)]
    pixels = rgb.reshape(-1, 3)[idx]
    lab = rgb_to_lab(pixels)

    names, labs = [], []
    for fam, spec in palette["materials"].items():
        for h in spec.get("hex", []):
            names.append(fam)
            labs.append(rgb_to_lab(hex_rgb(h)[None, :])[0])
    pal_lab = np.asarray(labs)
    names = np.asarray(names)
    if len(pal_lab) == 0:
        return {"evaluated": False, "reason": "palette empty"}

    d = np.linalg.norm(lab[:, None, :] - pal_lab[None, :, :], axis=2)
    nearest = d.argmin(axis=1)
    dmin = d[np.arange(len(lab)), nearest]
    fam = names[nearest]
    uniq, counts = np.unique(fam, return_counts=True)
    coverage = {str(u): round(float(c / len(fam)), 3) for u, c in zip(uniq, counts)}

    out = {
        "evaluated": True,
        "delta_e_mean": round(float(dmin.mean()), 2),
        "delta_e_p90": round(float(np.percentile(dmin, 90)), 2),
        "family_coverage": coverage,
        "sampled_px": int(len(lab)),
    }
    if expected and expected != "auto":
        sel = fam == expected
        out["expected"] = expected
        out["expected_fraction"] = round(float(sel.mean()), 3)
        # distance to the expected family's own swatches
        exp_idx = np.where(names == expected)[0]
        if len(exp_idx):
            dd = d[:, exp_idx].min(axis=1)
            out["expected_delta_e_mean"] = round(float(dd.mean()), 2)
            out["expected_delta_e_p90"] = round(float(np.percentile(dd, 90)), 2)
    return out


def periodicity_score(gray: np.ndarray, mask: np.ndarray) -> float:
    """Normalized off-centre autocorrelation peak (0..1).

    A tiled/repeated pattern correlates strongly with itself at a non-zero shift;
    a natural surface has a lower, broader correlation. Zero-lag and the very
    lowest frequencies are excluded. This is a tripwire, not a hard gate.
    """
    if not mask.any():
        return 0.0
    h, w = gray.shape
    m = mask.astype(np.float64)
    data = (gray - float(gray[mask].mean())) * m
    data = data * np.outer(np.hanning(h), np.hanning(w))
    f = np.fft.fft2(data)
    ac = np.fft.fftshift(np.fft.ifft2(f * np.conj(f)).real)
    ac /= (float(ac.max()) + 1e-9)
    yy, xx = np.indices(ac.shape)
    cy, cx = h // 2, w // 2
    r2 = (yy - cy) ** 2 + (xx - cx) ** 2
    ac[r2 < (min(h, w) * 0.03) ** 2] = 0.0
    return round(float(ac.max()), 3)


def ssim(a: np.ndarray, b: np.ndarray, sigma: float = 1.5) -> float:
    a = a.astype(np.float64)
    b = b.astype(np.float64)
    mu_a = ndimage.gaussian_filter(a, sigma)
    mu_b = ndimage.gaussian_filter(b, sigma)
    va = ndimage.gaussian_filter(a * a, sigma) - mu_a * mu_a
    vb = ndimage.gaussian_filter(b * b, sigma) - mu_b * mu_b
    cov = ndimage.gaussian_filter(a * b, sigma) - mu_a * mu_b
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    s = ((2 * mu_a * mu_b + c1) * (2 * cov + c2)) / \
        ((mu_a ** 2 + mu_b ** 2 + c1) * (va + vb + c2))
    return float(s.mean())


def iou(mask_a: np.ndarray, mask_b: np.ndarray) -> float:
    inter = np.logical_and(mask_a, mask_b).sum()
    union = np.logical_or(mask_a, mask_b).sum()
    return float(inter / union) if union else 0.0


# -------------------------------------------------------------------------- rubric
def load_palette(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def infer_material(target: str) -> str:
    t = (target or "").lower()
    # mixed floor tiles: stone + moss / stone + leaves / soil + pebbles
    if "floor_moss" in t or "floor_maple" in t or "floor_gravel" in t:
        return "auto"
    if "floor_dirt" in t or "dirt" in t or "soil" in t:
        return "dirt"
    # a mossy wall is a mixed stone + moss family; do not demand 50% pure moss
    if "moss" in t and ("wall" in t or "stone" in t):
        return "auto"
    if "tree_trunk" in t or "log" in t:
        return "wood"
    if any(k in t for k in ("tree_canopy", "bush", "grass", "tuft", "moss")):
        return "moss"
    if any(k in t for k in ("gold", "treasure")):
        return "gold"
    if any(k in t for k in ("wood", "chest", "barrel", "table", "cupboard", "door_leaf")):
        return "wood"
    if any(k in t for k in ("steel", "iron", "vault", "grate", "brazier")):
        return "metal"
    if any(k in t for k in ("carpet", "rug", "cloth")):
        return "cloth"
    if "dirt" in t or "soil" in t:
        return "dirt"
    return "stone"


def aggregate_views(views: dict) -> dict:
    """One evidence bundle from the three metric cameras.

    iso = form/framing, macro = material/detail close-up, top = layout/repetition.
    Detail is the MAX across views (a close-up of a smooth prop must not erase the
    relief visible on the whole tile); repetition is the MEDIAN (a repeated pattern
    should show in more than one angle).
    """
    def sil(v):
        return views.get(v, {}).get("silhouette", {})

    def tex(v):
        return views.get(v, {}).get("texture", {})

    def pal(v):
        return views.get(v, {}).get("palette", {})

    edge = max(tex("iso").get("edge_frac", 0.0),
               tex("macro").get("edge_frac", 0.0),
               tex("top").get("edge_frac", 0.0))
    detail = max(tex("iso").get("detail_ratio", 0.0),
                 tex("macro").get("detail_ratio", 0.0),
                 tex("top").get("detail_ratio", 0.0))
    color = max(tex("iso").get("colorfulness", 0.0),
                tex("macro").get("colorfulness", 0.0),
                tex("top").get("colorfulness", 0.0))
    periods = [views.get(v, {}).get("periodicity", 0.0) for v in ("iso", "macro", "top")]
    pm = pal("macro")
    return {
        "shape": sil("iso"),
        "coverage": sil("iso").get("coverage", 0.0),
        "clipped": sil("iso").get("clipped", False),
        "complexity": sil("iso").get("complexity", 0.0),
        "edge_frac": edge,
        "detail_ratio": detail,
        "colorfulness": color,
        "delta_e": pm.get("delta_e_mean", 999.0) if pm.get("evaluated") else 999.0,
        "expected_fraction": pm.get("expected_fraction", 1.0),
        "periodicity": float(np.median(periods)) if periods else 0.0,
    }


def score_report(views: dict, geo: dict, expected: str, ref_ssim: float | None) -> dict:
    agg = aggregate_views(views)
    shape = agg["shape"]
    cov = agg["coverage"]
    cx = agg["complexity"]
    s = {}
    s["silhouette"] = 2 if (cx >= TH["silhouette_complexity_good"]
                            and TH["coverage_min"] <= cov <= TH["coverage_max"]) else \
                      1 if (cx >= TH["silhouette_complexity_ok"] and cov >= TH["coverage_min"]) else 0
    s["composition"] = 2 if (not agg["clipped"] and TH["coverage_min"] <= cov <= TH["coverage_max"]) else \
                       1 if (cov >= TH["coverage_min"]) else 0

    ef = agg["edge_frac"]
    dr = agg["detail_ratio"]
    s["detail"] = 2 if (ef >= TH["edge_frac_good"] and dr >= TH["detail_ratio_good"]) else \
                  1 if ef >= TH["edge_frac_ok"] else 0

    col = agg["colorfulness"]
    de = agg["delta_e"]
    exp_frac = agg["expected_fraction"] if expected != "auto" else 1.0
    s["variation"] = 2 if (col >= TH["colorfulness_good"] and de <= TH["delta_e_good"]
                           and exp_frac >= 0.5) else \
                     1 if (col >= TH["colorfulness_ok"] or de <= TH["delta_e_ok"]) else 0

    periodicity = agg["periodicity"]
    s["repetition"] = 2 if periodicity <= TH["periodicity_good"] else \
                      1 if periodicity <= TH["periodicity_ok"] else 0

    # printability is only scored when the caller asked for print gates
    if geo.get("print_gates_evaluated"):
        ok = geo.get("health") and geo.get("print_gates_ok")
        th = geo.get("thickness_ok")
        s["printability"] = 2 if (ok and th is not False) else 1 if geo.get("health") else 0
    else:
        s["printability"] = None

    s["reference"] = None
    if ref_ssim is not None:
        s["reference"] = 2 if ref_ssim >= TH["ref_ssim_good"] else \
                         1 if ref_ssim >= TH["ref_ssim_ok"] else 0

    scored = {k: v for k, v in s.items() if v is not None}
    total = float(sum(scored.values()))
    max_total = 2.0 * len(scored)
    ratio = total / max_total if max_total else 0.0
    hard_zero = any(s.get(k) == 0 for k in ("silhouette", "detail", "composition"))
    # Only deterministic/structural failures are hard. A flat render is a "refine"
    # (or a --strict failure), not a crash: the verifier exists to coach, not to
    # pretend an aesthetic metric is ground truth.
    hard_fail = (not geo.get("health")) or shape.get("empty", True)
    passed = (ratio >= TH["rubric_pass_ratio"]) and not hard_zero and not hard_fail
    verdict = "reject" if hard_fail else "accept" if passed else "refine"
    return {
        "scores": s,
        "scored_total": total,
        "max_total": max_total,
        "ratio": round(ratio, 3),
        "hard_fail": bool(hard_fail),
        "passed": bool(passed),
        "verdict": verdict,
        "evidence": agg,
    }


def coaching(views: dict, score: dict, geo: dict, expected: str) -> list[dict]:
    agg = score.get("evidence") or aggregate_views(views)
    shape = agg["shape"]
    s = score["scores"]
    out = []

    def add(sev, dim, action):
        out.append({"severity": sev, "dimension": dim, "action": action})

    if not geo.get("health"):
        add("blocker", "geometry", "Mesh health gate failed (watertight/volume/one body). Fix before any aesthetic work.")
    if shape.get("empty"):
        add("blocker", "framing", "No foreground detected in the metrics render. Check the magenta background/scale ref.")
    if shape.get("clipped"):
        add("major", "framing", "Silhouette touches the frame; lower zoom or re-target the camera.")
    if agg["coverage"] < TH["coverage_min"]:
        add("major", "framing", "Model occupies <5% of the frame; tighten framing before judging detail.")
    if s.get("silhouette", 2) <= 1:
        add("major", "form", "Silhouette too simple/blob-like; add lobes, gaps, and broken edges before material polish.")
    if s.get("detail", 2) <= 1:
        add("major", "detail", "Low meso/micro energy; add relief or shading variation (edge_frac/detail_ratio are low).")
    if s.get("variation", 2) <= 1:
        add("major", "material", "Low albedo/roughness variation; check palette, vertex-colour noise, and AO.")
    if expected != "auto" and agg["expected_fraction"] < 0.5:
        add("major", "material", f"Only {agg['expected_fraction']:.0%} of pixels read as {expected}; check base colour.")
    if s.get("repetition", 2) <= 1:
        add("minor", "variation", "Periodic pattern detected; vary seed, scale, rotation, or species mix.")
    if not out:
        add("info", "ok", "All measured gates are in range; do a human/VLM pass against the reference board.")
    order = {"blocker": 0, "major": 1, "minor": 2, "info": 3}
    return sorted(out, key=lambda x: order.get(x["severity"], 9))


# ---------------------------------------------------------------------- rendering
def metrics_images(tag: str) -> dict[str, Path]:
    return {v: RENDER / f"{tag}_m_{v}.png" for v in ("iso", "macro", "top")}


def needs_shoot(model_path: Path, tag: str) -> bool:
    imgs = metrics_images(tag)
    if not all(p.exists() for p in imgs.values()):
        return True
    if model_path.exists():
        newest = max(p.stat().st_mtime for p in imgs.values())
        if model_path.stat().st_mtime > newest:
            return True
    return False


def run_shoot(model: str, tag: str, target: str, isolate: bool) -> None:
    port = int(os.environ.get("SHOOT_PORT") or project_port(ROOT.name))
    try:
        served = urllib.request.urlopen(
            f"http://localhost:{port}/__project__", timeout=3).read().decode().strip()
        if served != ROOT.name:
            raise RuntimeError(f"port {port} serves '{served}', not '{ROOT.name}'")
    except Exception as exc:
        raise RuntimeError(
            f"cannot reach this project's viewer on port {port}: {exc}\n"
            f"start it with:  .venv\\Scripts\\python.exe src\\serve.py"
        ) from exc

    env = os.environ.copy()
    env["SHOOT_METRICS"] = "1"
    env.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(ROOT / ".cache" / "ms-playwright"))
    if target:
        env["SHOOT_TARGET"] = target
    if isolate:
        env["SHOOT_ISOLATE"] = "1"
    cmd = [sys.executable, str(SRC / "shoot.py"), model, tag]
    print("running:", " ".join(cmd))
    subprocess.run(cmd, cwd=str(ROOT), env=env, check=True)


# -------------------------------------------------------------------------- report
BLIND_PROMPT = """\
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
"""

BLIND_VERDICT = """\
# Blind verdict (fill after the blind sub-agent runs)

- Guess (what is the object?):
- Purpose / affordances seen:
- Evidence (image regions):
- Ambiguity / rejected alternatives:
- Confidence:
- Generic rubric: silhouette= composition= detail= variation= repetition= printability=
- Defects (location -> defect -> severity -> cause -> one fix):
- Highest-leverage change:
- Rejection criterion:
- Interrogation notes (what we asked after the guess; what would change the guess):
"""


def write_blind_kit(report_dir, paths):
    """Neutral, HUD-free images + a minimal prompt for a fresh blind sub-agent.

    Deliberately contains no tag, model name, part name, material, theme or spec.
    The sub-agent must guess what the object is before it scores anything.
    """
    blind = report_dir / "blind"
    blind.mkdir(parents=True, exist_ok=True)
    images = []
    for i, view in enumerate(("iso", "macro", "top"), 1):
        dst = blind / f"img{i}.png"
        shutil.copy2(paths[view], dst)
        images.append(str(dst.relative_to(ROOT)))
    (blind / "blind_prompt.md").write_text(BLIND_PROMPT, encoding="utf-8")
    verdict = blind / "blind_verdict.md"
    if not verdict.exists():
        verdict.write_text(BLIND_VERDICT, encoding="utf-8")
    return {
        "blind_dir": str(blind.relative_to(ROOT)),
        "blind_prompt": str((blind / "blind_prompt.md").relative_to(ROOT)),
        "blind_images": images,
        "blind_verdict": str(verdict.relative_to(ROOT)),
    }


def build_markdown(report: dict) -> str:
    lines = []
    a = lines.append
    a(f"# Nature verification - `{report['model']}` / `{report['tag']}`")
    a("")
    a(f"**Verdict:** `{report['score']['verdict']}`  |  "
      f"ratio **{report['score']['ratio']:.2f}**  |  "
      f"hard fail **{report['score']['hard_fail']}**")
    a("")
    a(f"- generated: {report['generated']}")
    a(f"- target: {report['target'] or '(whole model)'}")
    if report["geometry"].get("filtered_to_target"):
        a("- geometry table: target only")
    if report["geometry"].get("target_not_found"):
        a(f"- WARNING: target `{report['geometry']['target_not_found']}` not found; "
          "geometry table shows the whole model")
    a(f"- expected material: {report['expected_material']}")
    a(f"- triangles: {report['geometry']['total_triangles']:,}")
    a(f"- images: `{report['paths']['contact']}`")
    a("")
    a("## Geometry gates")
    a("")
    a("| part | watertight | volume | bodies | tris | overhang | bed | thickness p5 |")
    a("|---|---|---|---|---|---|---|---|")
    for p in report["geometry"]["parts"]:
        a(f"| {p['name']} | {p['watertight']} | {p['volume']} | {p['body_count']} | "
          f"{p['triangles']} | {p.get('overhang_frac', '-')} | "
          f"{p.get('bed_contact_frac', '-')} | {p.get('thickness_proxy_p5_mm', '-')} |")
    a("")
    if report["geometry"].get("print_pose_note"):
        a(f"> {report['geometry']['print_pose_note']}")
        a("")
    a("## Image metrics")
    a("")
    a("| view | coverage | complexity | clipped | edge_frac | detail_ratio | colorfulness | deltaE | periodicity |")
    a("|---|---|---|---|---|---|---|---|---|")
    for v in ("iso", "macro", "top"):
        d = report["metrics"].get(v, {})
        sh = d.get("silhouette", {})
        tx = d.get("texture", {})
        pa = d.get("palette", {})
        a(f"| {v} | {sh.get('coverage', '-')} | {sh.get('complexity', '-')} | "
          f"{sh.get('clipped', '-')} | {tx.get('edge_frac', '-')} | "
          f"{tx.get('detail_ratio', '-')} | {tx.get('colorfulness', '-')} | "
          f"{pa.get('delta_e_mean', '-')} | {d.get('periodicity', '-')} |")
    a("")
    a("## Scores (0-2)")
    a("")
    a("| dimension | score |")
    a("|---|---|")
    for k, v in report["score"]["scores"].items():
        a(f"| {k} | {v if v is not None else 'not evaluated'} |")
    a("")
    a(f"Total: **{report['score']['scored_total']:.0f}/{report['score']['max_total']:.0f}** "
      f"(pass at {TH['rubric_pass_ratio']:.0%}, no 0 in silhouette/detail/composition).")
    a("")
    a("## Coaching (highest leverage first)")
    a("")
    for i, c in enumerate(report["coaching"], 1):
        a(f"{i}. **{c['severity']} / {c['dimension']}** - {c['action']}")
    a("")
    a("## Blind verifier (required)")
    a("")
    a("Run a **fresh sub-agent** with ONLY the three HUD-free images and the text in")
    a(f"`{report['paths'].get('blind_prompt', 'blind/blind_prompt.md')}`.")
    a("Do not give it the tag, model name, part name, material, theme, spec, or your")
    a("rationale. It must **guess what the object is and what it is for BEFORE scoring**;")
    a(f"record that guess in `{report['paths'].get('blind_verdict', 'blind/blind_verdict.md')}`, "
      "then interrogate it.")
    a("Preview colour is not a purpose cue. The deterministic scores above are a tripwire,")
    a("not the final verdict. Protocol: `docs/AGENT-LOOP.md`.")
    a("")
    a("## Reproduce")
    a("")
    a("```powershell")
    a(report["command"])
    a("```")
    a("")
    return "\n".join(lines) + "\n"


def append_ledger(report: dict, report_dir: Path) -> None:
    VERIFY.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": report["generated"],
        "model": report["model"],
        "tag": report["tag"],
        "target": report["target"],
        "expected_material": report["expected_material"],
        "verdict": report["score"]["verdict"],
        "ratio": report["score"]["ratio"],
        "hard_fail": report["score"]["hard_fail"],
        "scores": report["score"]["scores"],
        "top_fix": report["coaching"][0]["action"] if report["coaching"] else "",
        "report": str(report_dir / "report.json"),
    }
    with open(VERIFY / "ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------------------ main
def main() -> int:
    ap = argparse.ArgumentParser(description="Nature Phase-4 verifier")
    ap.add_argument("model", nargs="?", default="assembly.glb")
    ap.add_argument("tag", nargs="?", default="verify")
    ap.add_argument("--target", default="", help="part/node name to frame")
    ap.add_argument("--isolate", action="store_true", help="hide other parts")
    ap.add_argument("--shoot", dest="shoot", action="store_true", default=None,
                    help="force a fresh render set")
    ap.add_argument("--no-shoot", dest="shoot", action="store_false",
                    help="use existing renders only")
    ap.add_argument("--material", default="auto",
                    choices=["auto", "stone", "moss", "dirt", "wood", "metal", "gold", "cloth"])
    ap.add_argument("--ref", default="", help="aligned reference image for SSIM")
    ap.add_argument("--ref-mask", default="",
                    help="aligned white-on-black binary mask for IoU")
    ap.add_argument("--print", dest="print_gates", action="store_true",
                    help="evaluate overhang/bed contact (single print-orientation part)")
    ap.add_argument("--thickness", action="store_true", help="voxel EDT thickness proxy (slow)")
    ap.add_argument("--strict", action="store_true", help="exit 1 when the rubric fails")
    ap.add_argument("--json", action="store_true", help="print the full report JSON")
    ap.add_argument("--no-ledger", action="store_true")
    ap.add_argument("--report-dir", default="", help="default: tmp/verify/<tag>")
    args = ap.parse_args()

    model_path = model_path_for(args.model)
    tag = args.tag
    target = args.target.strip()
    expected = args.material if args.material != "auto" else (
        infer_material(target) if target else "auto")

    if args.shoot is None:
        args.shoot = needs_shoot(model_path, tag)

    try:
        if args.shoot:
            run_shoot(args.model, tag, target, args.isolate)
    except subprocess.CalledProcessError:
        print("shoot.py failed; see the render console above.", file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    paths = metrics_images(tag)
    missing = [str(p) for p in paths.values() if not p.exists()]
    if missing:
        print("missing metrics renders:\n  " + "\n  ".join(missing), file=sys.stderr)
        print("re-run with --shoot, or run src/shoot.py with SHOOT_METRICS=1.", file=sys.stderr)
        return 2

    # ---- render metrics
    palette = load_palette(PALETTE_JSON)
    views = {}
    for view, path in paths.items():
        rgb = load_metric_image(path)
        if rgb is None:
            continue
        mask, bg = foreground_mask(rgb)
        views[view] = {
            "path": str(path.relative_to(ROOT)),
            "background": [round(float(x), 3) for x in bg],
            "silhouette": silhouette_metrics(mask),
            "texture": texture_metrics(rgb, mask),
            "palette": palette_metrics(rgb, mask, palette, expected),
            "periodicity": periodicity_score(rgb.mean(axis=-1), mask),
        }

    ref_ssim = None
    ref_mask_iou = None
    if args.ref:
        try:
            ref = Image.open(resolverel(args.ref)).convert("RGB").resize((1100, 850), Image.LANCZOS)
            cur = Image.open(paths["macro"]).convert("RGB").resize((1100, 850), Image.LANCZOS)
            ref_ssim = round(ssim(np.asarray(cur.convert("L"), dtype=np.float64) / 255.0,
                                  np.asarray(ref.convert("L"), dtype=np.float64) / 255.0), 4)
        except Exception as exc:
            print(f"warning: could not read --ref: {exc}", file=sys.stderr)
    if args.ref_mask:
        try:
            rm = Image.open(resolverel(args.ref_mask)).convert("L").resize((1100, 850), Image.NEAREST)
            ref_mask = np.asarray(rm, dtype=np.float64) / 255.0 > 0.5
            cur_rgb = load_metric_image(paths["macro"])
            cur_mask, _ = foreground_mask(cur_rgb)
            ref_mask_iou = round(iou(cur_mask, ref_mask), 4)
        except Exception as exc:
            print(f"warning: could not read --ref-mask: {exc}", file=sys.stderr)

    geo = geometry_report(model_path, args.print_gates, args.thickness)
    if target:
        tparts = [p for p in geo["parts"] if p["name"] == target]
        if tparts:
            # a targeted run should report the target, not the whole catalog
            geo["parts"] = tparts
            geo["part_count"] = len(tparts)
            geo["total_triangles"] = sum(p["triangles"] for p in tparts)
            geo["health"] = all(
                p["watertight"] and p["volume"] and p["body_count"] == 1
                for p in tparts)
            if geo.get("print_gates_evaluated"):
                geo["print_gates_ok"] = all(
                    p.get("overhang_frac", 1.0) <= TH["overhang_max"]
                    and p.get("bed_contact_frac", 0.0) >= TH["bed_contact_min"]
                    for p in tparts)
            if geo.get("thickness_ok") is not None:
                geo["thickness_ok"] = all(
                    (p.get("thickness_proxy_p5_mm") is None
                     or p["thickness_proxy_p5_mm"] >= TH["thickness_min"])
                    for p in tparts)
            geo["filtered_to_target"] = target
        else:
            geo["target_not_found"] = target
    score = score_report(views, geo, expected, ref_ssim)
    coach = coaching(views, score, geo, expected)

    report_dir = resolverel(args.report_dir) if args.report_dir else VERIFY / tag
    report_dir.mkdir(parents=True, exist_ok=True)
    contact = RENDER / f"{tag}_contact.png"
    if contact.exists():
        shutil.copy2(contact, report_dir / "contact.png")
    for view, path in paths.items():
        shutil.copy2(path, report_dir / f"m_{view}.png")
    # neutral, HUD-free images + the blind sub-agent prompt (no tags/names/goals)
    blind = write_blind_kit(report_dir, paths)

    command = (f".venv\\Scripts\\python.exe src\\verify_nature.py {args.model} {tag}"
               + (f" --target {target}" if target else "")
               + (" --isolate" if args.isolate else "")
               + (f" --material {expected}" if expected != "auto" else "")
               + (" --print" if args.print_gates else "")
               + (" --strict" if args.strict else ""))
    report = {
        "generated": _dt.datetime.now().isoformat(timespec="seconds"),
        "model": args.model,
        "model_path": str(model_path.relative_to(ROOT)) if model_path.is_relative_to(ROOT) else str(model_path),
        "tag": tag,
        "target": target,
        "expected_material": expected,
        "paths": {
            "contact": str((report_dir / "contact.png").relative_to(ROOT)),
            "report": str((report_dir / "report.json").relative_to(ROOT)),
            "metrics": {v: str((report_dir / f"m_{v}.png").relative_to(ROOT)) for v in paths},
            **blind,
        },
        "thresholds": TH,
        "geometry": geo,
        "tasks": {v: w for v, w in views.items()},
        "metrics": {v: {k: w[k] for k in ("silhouette", "texture", "palette", "periodicity")}
                    for v, w in views.items()},
        "reference": {"ssim": ref_ssim, "mask_iou": ref_mask_iou,
                      "image": args.ref, "mask": args.ref_mask},
        "score": score,
        "coaching": coach,
        "command": command,
    }
    # avoid duplicate alias and keep the JSON tidy
    report.pop("tasks", None)

    (report_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (report_dir / "report.md").write_text(build_markdown(report), encoding="utf-8")
    if not args.no_ledger:
        append_ledger(report, report_dir)

    print(f"\nVERIFY {args.model} -> {report_dir.relative_to(ROOT)}")
    print(f"  verdict : {score['verdict']}  ratio {score['ratio']:.2f}  "
          f"hard_fail {score['hard_fail']}")
    print(f"  scores  : " + "  ".join(
        f"{k}={v if v is not None else '-'}" for k, v in score["scores"].items()))
    for i, c in enumerate(coach[:3], 1):
        print(f"  fix {i}   : [{c['severity']}] {c['action']}")
    print(f"  report  : {report_dir.relative_to(ROOT)}\\report.md")
    print(f"  images  : {contact.relative_to(ROOT) if contact.exists() else '(missing contact sheet)'}")

    if args.json:
        print(json.dumps(report, indent=2))

    if score["hard_fail"]:
        return 1
    if args.strict and not score["passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

