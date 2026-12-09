"""Shape lab runner: build one shape variant, render metrics-only, verify, log.

    python src/shape_lab.py --shape teapot --sweep 10
    python src/shape_lab.py --list

Requires the worktree server:  python src/serve.py 8399
Runs shoot.py with SHOOT_METRICS=1 SHOOT_ONLY_METRICS=1 (3 flat-magenta views),
then verify_nature.py <stl> <tag> --no-shoot --print (geometry + metrics + rubric).
"""
import argparse
import json
import os
import subprocess
import sys
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import shapes  # noqa: E402
import trimesh  # noqa: E402

PORT = os.environ.get("LAB_PORT", "8399")
PY = sys.executable
OUT = ROOT / "tmp" / "shapes"
VERIFY = ROOT / "tmp" / "verify"
CASES = ROOT / "tmp" / "shapes" / "cases.json"


def run(cmd, env=None):
    e = os.environ.copy()
    if env:
        e.update(env)
    p = subprocess.run(cmd, cwd=str(ROOT), env=e, capture_output=True, text=True)
    return p


def build_variant(name, variant):
    m = shapes.build(name, variant)
    m.process(validate=True)
    return m


def export(m, name, variant):
    OUT.mkdir(parents=True, exist_ok=True)
    stl = OUT / f"{name}_v{variant:02d}.stl"
    m.export(stl)
    glb = ROOT / "web" / f"lab_{name}_v{variant:02d}.glb"
    s = trimesh.Scene()
    s.add_geometry(m, node_name=name, geom_name=name)
    s.export(glb)
    return stl, glb


def render(glbname, tag):
    e = {"SHOOT_METRICS": "1", "SHOOT_ONLY_METRICS": "1",
         "SHOOT_PORT": str(PORT), "PLAYWRIGHT_BROWSERS_PATH": r"C:\code\dnd-map\.cache\ms-playwright"}
    return run([PY, str(ROOT / "src" / "shoot.py"), glbname, tag, str(PORT)], e)


def verify(stl_rel, tag):
    return run([PY, str(ROOT / "src" / "verify_nature.py"), str(stl_rel), tag,
                "--no-shoot", "--print"])


def load_report(tag):
    p = VERIFY / tag / "report.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def neutral_blind(tag, shape_name, variant):
    """Copy the blind kit to a neutral path so a blind sub-agent cannot see the name."""
    src = VERIFY / tag / "blind"
    if not src.exists():
        return None
    CASES.parent.mkdir(parents=True, exist_ok=True)
    cases = json.loads(CASES.read_text()) if CASES.exists() else {}
    case = f"case{len(cases)+1:02d}"
    dst = ROOT / "tmp" / "blind" / case
    dst.mkdir(parents=True, exist_ok=True)
    for i in (1, 2, 3):
        shutil.copy2(src / f"img{i}.png", dst / f"img{i}.png")
    shutil.copy2(src / "blind_prompt.md", dst / "blind_prompt.md")
    cases[case] = {"shape": shape_name, "variant": variant, "tag": tag,
                   "images": [f"tmp/blind/{case}/img{i}.png" for i in (1, 2, 3)]}
    CASES.write_text(json.dumps(cases, indent=2), encoding="utf-8")
    return case


def one(name, variant):
    tag = f"{name}_v{variant:02d}"
    try:
        m = build_variant(name, variant)
    except Exception as exc:
        print(f"  X  {tag}: BUILD ERROR {exc}")
        return {"tag": tag, "variant": variant, "error": str(exc)}
    stl, glb = export(m, name, variant)
    r = render(glb.name, tag)
    if r.returncode != 0:
        print(f"  X  {tag}: RENDER ERROR\n{r.stderr[-500:]}")
    v = verify(stl.relative_to(ROOT), tag)
    rep = load_report(tag)
    if rep is None:
        print(f"  X  {tag}: VERIFY ERROR\n{v.stdout[-400:]}{v.stderr[-400:]}")
        return {"tag": tag, "variant": variant, "error": "verify"}
    score = rep["score"]
    geo = rep["geometry"]["parts"][0] if rep["geometry"]["parts"] else {}
    row = {
        "tag": tag, "variant": variant,
        "watertight": bool(geo.get("watertight")),
        "bodies": geo.get("body_count"),
        "ratio": score["ratio"], "verdict": score["verdict"],
        "hard_fail": score["hard_fail"],
        "scores": score["scores"],
        "overhang": geo.get("overhang_frac"), "bed": geo.get("bed_contact_frac"),
        "thickness_p5": geo.get("thickness_proxy_p5_mm"),
        "top_fix": (rep["coaching"][0]["action"] if rep["coaching"] else ""),
    }
    with open(OUT / f"{name}_ledger.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    print(f"  {row['verdict']:6s} {tag}  ratio {row['ratio']:.2f}  "
          f"hard {row['hard_fail']}  bodies {row['bodies']}  "
          f"overhang {row['overhang']}  bed {row['bed']}  | {row['top_fix'][:60]}")
    return row


def sweep(name, n):
    rows = []
    for v in range(n):
        rows.append(one(name, v))
    ok = [r for r in rows if not r.get("error") and r.get("watertight") and r.get("bodies") == 1]
    ok.sort(key=lambda r: (r["hard_fail"], -r["ratio"]))
    print("\n  --- sweep summary ---")
    for r in rows:
        if r.get("error"):
            print(f"  v{r['variant']:02d}  ERROR {r['error']}")
        else:
            print(f"  v{r['variant']:02d}  {r['verdict']:6s} ratio {r['ratio']:.2f} "
                  f"wt {r['watertight']} bodies {r['bodies']} hard {r['hard_fail']}")
    if ok:
        best = ok[0]
        case = neutral_blind(best["tag"], name, best["variant"])
        print(f"  BEST {best['tag']} ratio {best['ratio']:.2f}  blind case {case}")
        return best
    print("  BEST (none passed geometry)")
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shape", required=True)
    ap.add_argument("--sweep", type=int, default=10)
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    if args.list:
        print(", ".join(sorted(shapes.SHAPES)))
        return
    print(f"shape lab: {args.shape} x{args.sweep}")
    sweep(args.shape, args.sweep)


if __name__ == "__main__":
    main()
