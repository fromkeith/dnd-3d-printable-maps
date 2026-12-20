"""Gather licensed reference art for the ``nature2`` set (art-first pipeline).

Phase 1 of `docs/reference/nature2/README.md`: a small, honest moodboard of
real photographs to art-direct the concept sheets. Images come from Wikimedia
Commons, are filtered to redistributable licences, and keep their attribution
in ``SOURCES.md``.

The workflow is deliberately three steps so a human/agent *looks* at the
candidates before any of them become a reference:

    # 1. download candidates into scratch (never into the committed refs/)
    python sets/nature2/src/gather_refs.py gather

    # 2. contact sheet -> read it, choose one per subject
    python sets/nature2/src/gather_refs.py sheet

    # 3. promote the picks and write SOURCES.md
    python sets/nature2/src/gather_refs.py select ^
        --pick oak_bark=1,canopy=2,fern=1,...

Scratch lives in ``tmp/nature2/`` (project rule: no OS temp dir). Only the
selected images are copied into ``docs/reference/nature2/refs/``.
"""

from __future__ import annotations

import argparse
import html
import io
import json
import os
import re
import shutil
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
SCRATCH = os.path.join(ROOT, "tmp", "nature2")
REF_DIR = os.path.join(ROOT, "docs", "reference", "nature2")
REFS = os.path.join(REF_DIR, "refs")
SOURCES = os.path.join(REF_DIR, "SOURCES.md")
REGISTRY = os.path.join(SCRATCH, "candidates.json")

UA = ("dnd-map-nature2-references/1.0 "
      "(https://github.com/; contact: local project) python-urllib")
API = "https://commons.wikimedia.org/w/api.php"

# subject slug -> (search query, why it is on the board)
SUBJECTS = {
    "oak_bark": ("oak tree bark close up", "trunk/bark relief language"),
    "canopy": ("forest canopy green leaves summer", "leaf shape + canopy mass"),
    "fern": ("fern leaves forest", "undergrowth frond vocabulary"),
    "leaf_litter": ("forest floor leaf litter", "floor scatter density + value break-up"),
    "mossy_boulder": ("moss covered boulder forest", "rock form + moss edge break-up"),
    "fallen_log": ("fallen tree trunk forest moss", "log silhouette + decay detail"),
    "forest_path": ("forest dirt path", "path/floor grid language"),
    "mushrooms": ("mushrooms forest floor cluster", "scatter prop cluster language"),
    "tree_stump": ("tree stump cut rings", "cut-wood prop + top grain"),
    "roots": ("exposed tree roots forest", "root flare / ground transition"),
    "ivy": ("ivy climbing tree trunk", "vine relief on an upright surface"),
    "grass_tuft": ("Deschampsia cespitosa", "tuft blade rhythm"),
}

# exact Commons titles that are known-good; they are fetched before the search
# results so a curated board is reproducible, not luck-of-the-ranking.
PINNED = {
    "canopy": ["File:Backlit maple leaves (265929049).jpg"],
}

# Licences we can redistribute (CC0/PD and attribution licences, no NC/ND).
ALLOW = re.compile(
    r"^(cc0|public domain|pd|cc by(?!-nc|-nd)|cc-by(?!-nc|-nd))",
    re.IGNORECASE)


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read()


def _api(params: dict) -> dict:
    q = urllib.parse.urlencode({**params, "format": "json"})
    return json.loads(_get(f"{API}?{q}").decode("utf-8"))


def _clean(value: str | None) -> str:
    if not value:
        return ""
    text = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _license_ok(meta: dict) -> tuple[bool, str]:
    short = _clean(meta.get("LicenseShortName", {}).get("value"))
    return bool(short and ALLOW.search(short)), short


def gather(per_subject: int, width: int, only: str | None = None) -> None:
    os.makedirs(os.path.join(SCRATCH, "candidates"), exist_ok=True)
    registry: dict[str, list[dict]] = {}
    if os.path.exists(REGISTRY):
        with open(REGISTRY, encoding="utf-8") as fh:
            registry = json.load(fh)
    wanted = ([only] if only else list(SUBJECTS))

    for slug in wanted:
        query, why = SUBJECTS[slug]
        print(f"[{slug}] searching: {query}")
        pages = []
        if slug in PINNED:
            pinned = _api({
                "action": "query",
                "titles": "|".join(PINNED[slug]),
                "prop": "imageinfo",
                "iiprop": "url|size|mime|sha1|extmetadata",
                "iiurlwidth": str(width),
            })
            pages += list((pinned.get("query") or {}).get("pages", {}).values())
            for i, page in enumerate(pages):
                page["index"] = i - 100  # pinned first, then search order
        data = _api({
            "action": "query",
            "generator": "search",
            "gsrsearch": f"{query} filetype:bitmap",
            "gsrnamespace": "6",
            "gsrlimit": str(max(per_subject * 4, 12)),
            "prop": "imageinfo",
            "iiprop": "url|size|mime|sha1|extmetadata",
            "iiurlwidth": str(width),
        })
        pages = pages + list((data.get("query") or {}).get("pages", {}).values())
        # generator=search returns results in index order already; keep it.
        seen_page: set[int] = set()
        unique = []
        for page in pages:
            pid = page.get("pageid")
            if pid in seen_page:
                continue
            seen_page.add(pid)
            unique.append(page)
        pages = unique
        pages.sort(key=lambda p: p.get("index", 999))

        picks: list[dict] = []
        seen_sha: set[str] = set()
        for page in pages:
            if len(picks) >= per_subject:
                break
            info = (page.get("imageinfo") or [{}])[0]
            if not info.get("thumburl"):
                continue
            if info.get("mime") not in ("image/jpeg", "image/png"):
                continue
            if info.get("width", 0) < 900:
                continue
            sha = info.get("sha1", "")
            if sha in seen_sha:
                continue
            ok, short = _license_ok(info.get("extmetadata") or {})
            if not ok:
                continue
            seen_sha.add(sha)
            idx = len(picks) + 1
            ext = ".png" if info["mime"] == "image/png" else ".jpg"
            local = os.path.join(SCRATCH, "candidates",
                                 f"{slug}_{idx}{ext}")
            try:
                blob = _get(info["thumburl"])
                with open(local, "wb") as fh:
                    fh.write(blob)
            except Exception as exc:  # noqa: BLE001 - report and continue
                print(f"    ! download failed: {exc}")
                continue

            meta = info.get("extmetadata") or {}
            picks.append({
                "subject": slug,
                "index": idx,
                "why": why,
                "file": os.path.relpath(local, ROOT),
                "title": page.get("title", ""),
                "page": info.get("descriptionurl", ""),
                "license": short,
                "license_url": _clean(
                    meta.get("LicenseUrl", {}).get("value")),
                "artist": _clean(meta.get("Artist", {}).get("value")),
                "credit": _clean(meta.get("Credit", {}).get("value")),
                "width": info.get("width"),
                "height": info.get("height"),
                "sha1": sha,
            })
            print(f"    {idx}: {page.get('title','?')}  [{short}]")

        registry[slug] = picks

    with open(REGISTRY, "w", encoding="utf-8") as fh:
        json.dump(registry, fh, indent=2)

    total = sum(len(v) for v in registry.values())
    print(f"\n{total} candidates -> {os.path.relpath(SCRATCH, ROOT)}")
    print("Next: gather_refs.py sheet, read the sheet, then select.")


def _font(size: int):
    from PIL import ImageFont
    for name in ("arial.ttf", "segoeui.ttf"):
        path = os.path.join(os.environ.get("WINDIR", r"C:\Windows"),
                            "Fonts", name)
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def sheet(cell: int = 320, cols: int = 4) -> None:
    from PIL import Image, ImageDraw

    with open(REGISTRY, encoding="utf-8") as fh:
        registry = json.load(fh)

    items = [it for picks in registry.values() for it in picks]
    if not items:
        raise SystemExit("no candidates: run `gather` first")

    rows = (len(items) + cols - 1) // cols
    label_h = 46
    out = Image.new("RGB", (cols * cell, rows * (cell + label_h)), "white")
    draw = ImageDraw.Draw(out)
    font = _font(14)

    for i, it in enumerate(items):
        x = (i % cols) * cell
        y = (i // cols) * (cell + label_h)
        with Image.open(os.path.join(ROOT, it["file"])) as im:
            im = im.convert("RGB")
            im.thumbnail((cell - 8, cell - 8))
            out.paste(im, (x + (cell - im.width) // 2,
                           y + (cell - im.height) // 2))
        tag = f"{it['subject']}[{it['index']}]"
        draw.text((x + 4, y + cell + 3), tag, fill="black", font=font)
        lic = it["license"][:34]
        draw.text((x + 4, y + cell + 22), lic, fill="#555555", font=font)

    path = os.path.join(SCRATCH, "contact_sheet.jpg")
    out.save(path, quality=88)
    print(f"contact sheet -> {os.path.relpath(path, ROOT)}  "
          f"({len(items)} candidates, {cols} cols)")


def select(picks: str) -> None:
    with open(REGISTRY, encoding="utf-8") as fh:
        registry = json.load(fh)

    chosen: list[dict] = []
    for token in picks.split(","):
        token = token.strip()
        if not token:
            continue
        slug, _, idx = token.partition("=")
        slug, idx = slug.strip(), int(idx)
        match = next((it for it in registry.get(slug, [])
                      if it["index"] == idx), None)
        if match is None:
            raise SystemExit(f"no candidate {slug}[{idx}]")
        chosen.append(match)

    os.makedirs(REFS, exist_ok=True)
    for it in chosen:
        ext = os.path.splitext(it["file"])[1]
        dest = os.path.join(REFS, f"{it['subject']}{ext}")
        shutil.copyfile(os.path.join(ROOT, it["file"]), dest)
        it["dest"] = os.path.relpath(dest, ROOT).replace("\\", "/")
        print(f"{it['subject']:<16} <- {it['title']}  [{it['license']}]")

    lines = [
        "# nature2 reference sources",
        "",
        "Photographs gathered from Wikimedia Commons for the `nature2` "
        "moodboard. Each row keeps its original file page, author and licence; "
        "the local copy is a resized thumbnail.",
        "",
        "| subject | why it is on the board | file | author | licence | source |",
        "|---|---|---|---|---|---|",
    ]
    for it in chosen:
        artist = (it.get("artist") or "unknown").replace("|", "/")
        lines.append(
            f"| `{it['subject']}` | {it['why']} | [{os.path.basename(it['dest'])}]"
            f"({it['dest']}) | {artist} | {it['license']} | "
            f"[Commons]({it['page']}) |")
    lines += [
        "",
        "Licence notes: only CC0, public-domain and CC BY / CC BY-SA files are "
        "accepted (no NC/ND). Attribution above satisfies the BY terms; the "
        "CC BY-SA thumbnails stay under the same licence. These are reference "
        "images, not shipped assets.",
        "",
    ]
    with open(SOURCES, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    # machine-readable sidecar for the board/palette builders
    with open(os.path.join(REF_DIR, "refs.json"), "w", encoding="utf-8") as fh:
        json.dump(chosen, fh, indent=2)

    print(f"\nSOURCES.md -> {os.path.relpath(SOURCES, ROOT)}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("gather", help="download candidates into tmp/")
    g.add_argument("--per-subject", type=int, default=3)
    g.add_argument("--width", type=int, default=1200)
    g.add_argument("--only", help="refresh a single subject slug")

    s = sub.add_parser("sheet", help="render the candidate contact sheet")
    s.add_argument("--cell", type=int, default=320)
    s.add_argument("--cols", type=int, default=4)

    p = sub.add_parser("select", help="promote picks and write SOURCES.md")
    p.add_argument("--pick", required=True,
                   help="comma list, e.g. oak_bark=1,canopy=2")

    args = ap.parse_args(argv)
    # Commons titles are UTF-8; the Windows console is not.
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    if args.cmd == "gather":
        gather(args.per_subject, args.width, args.only)
    elif args.cmd == "sheet":
        sheet(args.cell, args.cols)
    else:
        select(args.pick)
    return 0


if __name__ == "__main__":
    sys.exit(main())
