"""Theme sets: the single source of truth for grouping parts into themes (R8.1).

A *set* is a theme, not a part type: a dwarven door, floor and wall all belong to
`dwarven`. One set owns exactly one GLB (`web/<set>.glb`), one README
(`sets/<set>/README.md`), one image per member (`sets/<set>/img/<name>.png`), one
print file per generated member (`sets/<set>/stl/<name>.stl`, routed by
`stlpaths.stlp`) and one bulk preset (see `docs/SETS.md`).

Membership is **derived from the registries**, never hand-written. The rules, in
order:

  1. an imported OpenForge reference piece             -> generic (connector cat.)
  2. a name in `THEME_OVERRIDES` (genuine exceptions)  -> as listed
  3. `template_*` (plain surfaces)                     -> template
  4. `base_*` (connector frames, incl. `base_swall_*`) -> generic
  5. the builder's module: `nature`                    -> nature
  6. the builder's module: `geo` (styled)              -> dwarven

`generic` is the ONE connector catalogue: our generated frames plus the imported
OpenForge bases for sizes we do not generate. An imported piece is listed only
when no generated frame is contract-identical to it (the same comparison that
fills the README's *contract-identical to* column); a twin is dropped because the
generated frame is the one the surfaces pair with.

A name that matches none of them raises `ThemeError` and fails the build, so a
new part can never silently land in the wrong set. Add a genuine exception to
`THEME_OVERRIDES` (and say why) - do not add a member list.

`write_all()` is called by `src/build.py`; `run_checks()` runs inside the normal
invariant suite. Screenshots are rendered from the set GLBs by
`src/shoot_sets.py` (needs `src/serve.py` running).
"""
from __future__ import annotations

import math
import os
import types

import params as P

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETS_DIR = os.path.join(ROOT, "sets")
WEB_DIR = os.path.join(ROOT, "web")

SET_ORDER = ("generic", "template", "dwarven", "nature", "nature2")

SET_META = {
    "generic": {
        "title": "Connector catalogue",
        "blurb": "Every OpenForge 2.0 connector in one catalogue: our generated "
                 "frames plus the imported reference bases for the sizes we do "
                 "not generate.",
        "intro": (
            "One connector catalogue, no duplicates (docs/BASES.md). A **generated** "
            "row is a frame we build (`base_floor*`, `base_swall_*`, the curved "
            "platform corner): envelope, flex sockets and (for a wall base) the "
            "two locating bosses, nothing "
            "else. An **imported** row is an OpenForge 2.0 reference base we do not "
            "generate, shipped unmodified and attributed in NOTICE.md. Every styled "
            "piece is a **surface** that glues onto one of these, so this "
            "is the set you print first and reuse. A 2x2 floor base is hollow with a "
            "through-well; a wall base is solid with two low locating bosses on top "
            "that drop into blind pockets in the wall foot while glue sets. "
            "Magnets go in before the surface goes on (docs/OPENFORGE-SPEC.md). "
            "Where a size exists in both, it appears once: the two are the same "
            "connector by contract (measured, not assumed), so the imported twin is "
            "not listed beside ours - the *contract-identical to* column states the "
            "equivalence."
        ),
    },
    "template": {
        "title": "Template surfaces",
        "blurb": "The plain tops and wall bodies - the starting point for any new "
                 "styled part.",
        "intro": (
            "Plain surfaces with no theme relief (docs/OPENFORGE-SPEC.md). They "
            "are the reference geometry: a 2x2 floor top drops into the base well, "
            "1-wide tops are flat and glued, and the wall bodies drop onto "
            "`base_swall_<n>x1` over two locating bosses and are glued. Make a "
            "themed piece by decorating a template, never by adding a connector to a top."
        ),
    },
    "dwarven": {
        "title": "Dwarven Vault",
        "blurb": "The first map: the Dwarven Vault - floors, walls, doors, window, "
                 "hearth, vault door, dais, platforms, stairs, bridges and props.",
        "intro": (
            "Every styled piece authored in `src/geo.py` for the first map, the "
            "**Dwarven Vault**. "
            "Floors, walls, doorways, the window, the hearth, the round vault door, "
            "the dais and the platforms are **surfaces**; they ride a connector "
            "from `generic` (the *base needed* column names it). "
            "The door leaves and the vault wheel are the moving parts, and the "
            "props stand directly on the finished floor."
        ),
    },
    "nature": {
        "title": "Nature",
        "blurb": "Outdoor floor patterns and scatter - the nature kit authored in "
                 "`sets/nature/src/nature.py`.",
        "intro": (
            "The nature kit (docs/NATURE-KIT.md). Its four floors are **surfaces** "
            "on `base_floor`, like every other floor: the connector is in the base, "
            "each floor declares its own height (the dirt, moss, maple-litter and "
            "gravel beds all sit below the walkable plane) and each shows the 5-ft "
            "grid. The tuft, bush, log, tree trunk and canopy are floor dressing "
            "and carry no connector."
        ),
    },
    "nature2": {
        "title": "Nature II (art-first woodland)",
        "blurb": "A second temperate woodland set built art-first: leaf-litter, "
                 "mossy bedrock, relief-turf grass, cracked packed earth and "
                 "daisy meadow floors plus boulder, lashed-log and thicket "
                 "walls, authored in `sets/nature2/src/nature2.py`.",
        "intro": (
            "The art-first woodland set (docs/reference/nature2/README.md). Its "
            "floors are **surfaces** on `base_floor`, like every other floor: a dense "
            "leaf-litter carpet, mossy bedrock with pebble chips and cushions, "
            "round-2 low-relief textured turf (stitched comb grooves, quilted leaf "
            "patches, crosshatch moss cushions), crisscross-crackled packed earth "
            "with rippled damp hollows and low stones/clods, and a daisy meadow "
            "with flat embossed flower medallions. Its three natural **wall "
            "surfaces** ride `base_swall_2x1`: a mossy boulder outcrop on an "
            "earth/rubble bank, a lashed stacked-log barricade with stakes and "
            "sawn end grain, and a forest thicket on gnarled woody stems. Every "
            "pattern is tileable across the 50.8 mm tile and carries the 5-ft "
            "grid channel (R7.15)."
        ),
    },
}

# Genuine exceptions only. `base_stair` is a base by name but is a one-piece
# functional piece (BASE_H + STAIR_H tall) that pairs with the `stair` surface,
# not a connector frame - so it ships with the dwarven theme.
THEME_OVERRIDES = {
    "base_stair": "dwarven",
}

# Ordered name-prefix rules (first match wins). These are naming conventions, not
# member lists: a new `floor_*` styled builder is automatically dwarven by module.
PREFIX_RULES = (
    ("template_", "template"),
    # a bridge deck is a styled dwarven floor surface (a floor tile with kerbs);
    # it is authored in bases.py beside the floor-base kit, so name the family.
    ("bridge_", "dwarven"),
    ("base_", "generic"),
)

# Builder module -> theme. `geo` is the styled dwarven authoring module; `nature`
# is the nature kit. A builder from any other module must be named by a prefix
# rule (or overridden) or the build fails.
MODULE_RULES = {
    "nature": "nature",
    "nature2": "nature2",
    "geo": "dwarven",
}


class ThemeError(RuntimeError):
    """A part's theme could not be derived; the build must fail (R8.1)."""


# --------------------------------------------------------------------- registry
_IMPORTED = None
_IMPORTED_MESHES = None


def imported_labels():
    """Labels of the imported OpenForge pieces, from the import manifest."""
    global _IMPORTED
    if _IMPORTED is None:
        import build_openforge
        _IMPORTED = tuple(label for _fn, label in build_openforge.IMPORTS)
    return _IMPORTED


def imported_meshes():
    """{label: mesh} for the imported pieces, loaded once (references, never edited)."""
    global _IMPORTED_MESHES
    if _IMPORTED_MESHES is None:
        import trimesh
        import build_openforge
        out = {}
        for fn, label in build_openforge.IMPORTS:
            path = os.path.join(ROOT, "assets", "openforge", fn)
            if os.path.exists(path):
                out[label] = trimesh.load(path, force="mesh")
        _IMPORTED_MESHES = out
    return _IMPORTED_MESHES


def builder_module(builder):
    """The module a builder really comes from, including lambdas in `build.py`.

    A direct builder (`geo.floor_tile`) reports its own module. A registry lambda
    (`lambda: geo.floor_tile(cracked=True)`) reports `build`, so look at the
    modules its body references instead - never at the lambda's own module.
    """
    mod = getattr(builder, "__module__", "")
    if mod in MODULE_RULES:
        return mod
    code = getattr(builder, "__code__", None)
    if code is not None:
        g = getattr(builder, "__globals__", {})
        for name in code.co_names:
            obj = g.get(name)
            if isinstance(obj, types.ModuleType) and obj.__name__ in MODULE_RULES:
                return obj.__name__
    return mod


def derive_theme(name, builder=None, imported=False):
    """The theme for one part, or `ThemeError` if it cannot be derived."""
    if imported or name in imported_labels():
        return "generic"        # the connector catalogue holds imports too
    if name in THEME_OVERRIDES:
        return THEME_OVERRIDES[name]
    for prefix, theme in PREFIX_RULES:
        if name.startswith(prefix):
            return theme
    mod = builder_module(builder)
    if mod in MODULE_RULES:
        return MODULE_RULES[mod]
    raise ThemeError(
        f"{name!r} (builder module {mod!r}) has no derived theme and is not in "
        f"sets.THEME_OVERRIDES. Name it template_*/base_*, author it in geo/nature, "
        f"or add a documented override in src/sets.py (R8.1).")


# ------------------------------------------------------------------- membership
_CONNECTORS = "generic"
_TWINS = {}


def generated_connectors(builders=None):
    """Names of the connector frames WE generate (bases deriving to `generic`)."""
    if builders is None:
        import build
        builders = (build.PARTS, build.BASES)
    out = []
    for name, builder in builders[1].items():
        if name in imported_labels():
            continue
        if derive_theme(name, builder) == _CONNECTORS:
            out.append(name)
    return sorted(out)


def imported_twins(builders=None):
    """Imported labels that are the contract-identical twin of a generated frame.

    Derived, never listed: `build_openforge.reference_for` is the one comparison
    that also fills the README's *contract-identical to* column. The catalogue
    therefore cannot show the same connector twice, and the decision is measured
    geometry, not a name map (R8.1). Where several imported pieces pass the
    contract test (an electronics base shares the plain frame's sockets), the
    closest-volume match is the twin; the other is a genuinely different part and
    stays catalogued.
    """
    if builders is None:
        import build
        builders = (build.PARTS, build.BASES)
    gen = tuple(generated_connectors(builders))
    if gen in _TWINS:
        return _TWINS[gen]
    import build_openforge
    ref = imported_meshes()
    twins = set()
    for name in gen:
        label = build_openforge.reference_for(builders[1][name](), ref)
        if label:
            twins.add(label)
    if _TWINS:
        _TWINS.clear()
    _TWINS[gen] = frozenset(twins)
    return _TWINS[gen]


def _registry():
    """{source: {name: builder}} for every part the project knows about.

    Parts and bases come from the live registries passed by `build.py`; templates
    and imports come from their own manifests, so there is no second member list.
    """
    import build_templates
    return {
        "parts": {},          # filled by derive_members from PARTS
        "bases": {},
        "templates": {n: None for n in build_templates.templates()},
        "imported": {n: None for n in imported_labels()},
    }


def derive_members(builders=None):
    """{theme: [names]} derived from the part registries (R8.1).

    The registries are the source of truth: a name is a member the moment its
    builder is registered. `builders` is the `(PARTS, BASES)` pair; it defaults to
    the live `build` registries. An imported piece that is contract-identical to a
    generated frame is not listed: the generated frame is the one surfaces pair
    with, and the equivalence is recorded in its *contract-identical to* column.
    """
    if builders is None:
        import build
        builders = (build.PARTS, build.BASES)
    reg = _registry()
    reg["parts"] = dict(builders[0])
    reg["bases"] = dict(builders[1])

    twins = imported_twins(builders)
    members = {s: [] for s in SET_ORDER}
    seen = {}
    for source, items in reg.items():
        for name in sorted(items):
            if source == "imported" and name in twins:
                continue
            builder = items[name] if source in ("parts", "bases") else None
            theme = derive_theme(name, builder, imported=(source == "imported"))
            if theme not in members:
                raise ThemeError(f"{name!r} derived theme {theme!r} is not a set")
            if name in seen and seen[name] != theme:
                raise ThemeError(
                    f"{name!r} derives two themes: {seen[name]!r} and {theme!r}")
            seen[name] = theme
            if name not in members[theme]:
                members[theme].append(name)

    empty = [s for s, names in members.items() if not names]
    if empty:
        raise ThemeError(f"set(s) with no members: {empty}")
    return members


# ---------------------------------------------------------------- descriptions
_KINDS = (
    ("base_swall_", "separate-wall connector base"),
    ("base_stair", "one-piece stair base"),
    ("base_", "connector base"),
    ("template_floor_", "plain floor surface"),
    ("template_wall_", "plain wall surface"),
    ("of_", "imported OpenForge base"),
    ("floor_", "floor surface"),
    ("wall_", "wall surface"),
    ("window_", "window surface"),
    ("door_single_jamb", "single-doorway surface"),
    ("door_single_leaf", "single-door leaf (moving part)"),
    ("door_jamb", "double-doorway surface"),
    ("door_leaf", "door leaf (moving part)"),
    ("vault_frame", "round vault-door surface"),
    ("vault_wheel", "vault wheel (moving part)"),
    ("fireplace", "hearth surface"),
    ("bridge_", "bridge deck surface"),
    ("dais", "raised dais surface"),
    ("platform_corner_round", "round-corner platform surface"),
    ("platform", "raised platform surface"),
    ("stairs_spiral", "spiral stair"),
    ("stair", "straight stair"),
    ("column", "column prop"),
    ("frieze", "frieze insert"),
)


def kind_of(name, theme, mesh=None):
    """A short human label for the README table (presentation, not membership)."""
    if name in imported_labels():
        return "imported OpenForge base (unmodified)"
    if theme in ("nature", "nature2"):
        tag = "nature2" if theme == "nature2" else "nature"
        if name.startswith("floor_"):
            return (f"{tag} floor surface" if _is_surface(mesh)
                    else f"one-piece {tag} floor tile")
        if tag == "nature2" and name.startswith("wall_"):
            return "nature2 wall surface"
        if name.startswith("tree_"):
            return "tree part"
        return f"{tag} prop"
    for prefix, label in _KINDS:
        if name.startswith(prefix):
            return label
    return {"generic": "connector base", "template": "plain surface",
            "dwarven": "prop"}.get(theme, "part")


def _is_surface(mesh):
    """True if the part drops a locating skirt into a base well (a SURFACE).

    Derived from the as-built mesh, never a name list: a surface's underside is
    `FLOOR_SKIRT_H` below the base top (that is the skirt), while a one-piece
    tile sits on the bed at z = 0 (docs/OPENFORGE-SPEC.md).
    """
    if mesh is None:
        return False
    return float(mesh.bounds[0][2]) < P.BASE_H - P.FLOOR_SKIRT_H + 0.05


# ------------------------------------------------------------ base each needs
def _floor_base_for(sx, sy):
    """The standard floor base whose footprint matches a surface (derived)."""
    tol = 1.6
    for name, (bx, by) in (("base_floor", (P.TILE, P.TILE)),
                           ("base_floor_half", (P.TILE, P.GRID)),
                           ("base_floor_small", (P.GRID, P.GRID))):
        if abs(sx - bx) <= tol and abs(sy - by) <= tol:
            return name
        if abs(sx - by) <= tol and abs(sy - bx) <= tol:   # same base, rotated
            return name
    return None


def base_needed(name, mesh, theme):
    """Which connector base a surface needs, derived from its as-built size.

    Returns a base name or None. Rules are by role (name family + measured
    footprint), never a member->base table: a new 2x2 floor surface needs
    `base_floor` without being listed anywhere.
    """
    import bases

    if theme == "generic":
        return None
    ex = mesh.extents

    if theme == "template":
        if name.startswith("template_wall_"):
            return bases.wall_base_name(ex[0])
        return _floor_base_for(ex[0], ex[1])

    if theme in ("nature", "nature2"):
        # floors are SURFACES on base_floor once they carry the locating skirt;
        # an unconverted one-piece tile carries its own connector and a prop
        # just stands on the floor (both derived, never listed).
        if name.startswith("floor_") and _is_surface(mesh):
            return _floor_base_for(ex[0], ex[1])
        if theme == "nature2" and name.startswith("wall_"):
            return bases.wall_base_name(ex[0])
        return None

    # ---- dwarven ---------------------------------------------------------
    if name.startswith("bridge_"):
        return bases.bridge_base_name(bases.bridge_deck_width(mesh))
    if name.startswith("dais"):
        return "base_floor"
    if name.startswith("platform"):
        return ("base_platform_corner_round" if "corner" in name
                else "base_floor")
    if name.endswith("_leaf") or name == "vault_wheel":
        return None                     # moving part, not a surface on a base
    if name.startswith(("stair", "stairs_")) or name == "stair":
        return None                     # carries its own floor-sized footprint
    if name.startswith("floor_"):
        return _floor_base_for(ex[0], ex[1])
    if name.startswith(("wall_", "window_", "door_", "fireplace", "vault_frame")):
        return bases.wall_base_name(ex[0])
    return None                         # prop: stands on the finished floor


# --------------------------------------------------------------------- layout
def export_glb(scene, filename):
    """Bake materials and write a scene dict to web/<filename>.

    The one exporter for every catalogue/set GLB: node name == geom name == part
    name, so the viewer can isolate a part and the gates can find it.
    """
    import trimesh
    import materials
    from stlpaths import webpath

    s = trimesh.Scene()
    for name, mesh in scene.items():
        m = mesh.copy()
        materials.apply_to_mesh(m, name)          # per-vertex albedo (sRGB bytes)
        s.add_geometry(m, node_name=name, geom_name=name)
    out = webpath(filename)
    s.export(out)
    print(f"  glb  {os.path.relpath(out, ROOT)}")
    return out


def catalogue(items):
    """{name: mesh} on a shelf grid, each part sitting on the bed.

    One node per member, node name == member name, so the viewer can isolate a
    part for its screenshot and the completeness gate can find it in the GLB.
    """
    items = list(items)
    if not items:
        return {}
    cell = max(max(float(m.extents[0]), float(m.extents[1])) for _n, m in items) + 20.0
    cols = max(1, int(math.ceil(math.sqrt(len(items)))))
    out = {}
    for i, (name, mesh) in enumerate(items):
        r, c = divmod(i, cols)
        m = mesh.copy()
        m.apply_translation([c * cell, -r * cell, -float(mesh.bounds[0][2])])
        out[name] = m
    return out


# ---------------------------------------------------------------------- write
_STATE = None


def _size(mesh):
    ex = mesh.extents
    return f"{ex[0]:.1f} x {ex[1]:.1f} x {ex[2]:.1f}"


def _img_rel(name):
    return f"img/{name}.png"


def _readme(setname, rows):
    meta = SET_META[setname]
    ident = setname == "generic"
    lines = [
        f"# {meta['title']} set (`{setname}`)",
        "",
        meta["intro"],
        "",
        f"**{len(rows)} members.** One GLB: `web/{setname}.glb`. The screenshots "
        f"below are isolated renders of that GLB; the print files sit beside them "
        f"in `sets/{setname}/stl/`. Bulk preset "
        f"`{setname}-set` (mapping in `web/sets.json`).",
        "",
        ("| part | what it is | size X x Y x Z (mm) | contract-identical to | "
         "base needed | screenshot |" if ident else
         "| part | what it is | size X x Y x Z (mm) | base needed | screenshot |"),
        ("|---|---|---|---|---|---|" if ident else "|---|---|---|---|---|"),
    ]
    for r in rows:
        ref = ""
        if ident:
            if r["imported"]:
                cell = "— imported, no generated twin"
            elif r["reference"]:
                cell = f"`{r['reference']}`"
            else:
                cell = "— ours, no reference part"
            ref = cell + " | "
        lines.append(
            f"| `{r['name']}` | {r['kind']} | {r['size']} | {ref}"
            f"{('`' + r['needs'] + '`') if r['needs'] else '-'} | "
            f"![{r['name']}]({_img_rel(r['name'])}) |")
    lines += [
        "",
        "---",
        "",
        "Generated from the part registries by `src/build.py` - do not edit the "
        "table by hand (R8.1). Grouping rules and the completeness gate: "
        "[`docs/SETS.md`](../../docs/SETS.md). Regenerate the screenshots with "
        "`python src/shoot_sets.py`.",
        "",
    ]
    return "\n".join(lines)


def write_all(parts, base_parts, export, builders=None):
    """Write web/<set>.glb, sets/<set>/README.md, web/sets.json and web/index.html.

    `export(scene_dict, filename)` is `build.export_glb`: it bakes materials and
    writes into web/. Call this BEFORE `checks.run_checks()` so the completeness
    gate can read the files it just wrote. `builders` is `build.PARTS/BASES`.
    """
    global _STATE
    import build_templates
    import build_openforge

    members = derive_members(builders)

    # meshes for every set, from their own sources (no second build)
    template_meshes = build_templates.templates()
    imported = imported_meshes()

    meshes = {}
    for name in members["generic"]:
        # the one connector catalogue: generated frames plus imported extras
        meshes[name] = base_parts[name] if name in base_parts else imported[name]
    for name in members["template"]:
        meshes[name] = (template_meshes.get(name) or parts[name])
    for name in members["dwarven"] + members["nature"] + members["nature2"]:
        # a themed member can still be a base (base_stair ships with the stairs)
        meshes[name] = base_parts[name] if name in base_parts else parts[name]

    rows = {s: [] for s in SET_ORDER}
    for setname in SET_ORDER:
        for name in members[setname]:
            m = meshes[name]
            is_imported = name in imported
            rows[setname].append({
                "name": name,
                "kind": kind_of(name, setname, m),
                "size": _size(m),
                "needs": base_needed(name, m, setname),
                "imported": is_imported,
                # Which imported reference part is the SAME CONNECTOR by contract
                # (socket centres/count + extents), derived by comparison (R8.1).
                # An imported row is itself the reference; there is no twin.
                "reference": (build_openforge.reference_for(m, imported)
                              if setname == "generic" and not is_imported
                              else None),
                "img": _img_rel(name),
            })

    # ---- one GLB per set (catalogue: one node per member) -----------------
    for setname in SET_ORDER:
        export(catalogue([(n, meshes[n]) for n in members[setname]]),
               f"{setname}.glb")

    # ---- one README per set ----------------------------------------------
    for setname in SET_ORDER:
        d = os.path.join(SETS_DIR, setname)
        os.makedirs(d, exist_ok=True)
        os.makedirs(os.path.join(d, "img"), exist_ok=True)
        with open(os.path.join(d, "README.md"), "w", encoding="utf-8",
                  newline="\n") as fh:
            fh.write(_readme(setname, rows[setname]))
        print(f"  set  sets/{setname}/README.md  ({len(rows[setname])} members)")

    # ---- registry JSON + generated landing page --------------------------
    _STATE = {
        "members": members,
        "rows": rows,
        "bulk": bulk_presets(members, rows),
    }
    import json
    with open(os.path.join(WEB_DIR, "sets.json"), "w", encoding="utf-8",
              newline="\n") as fh:
        json.dump(_public(), fh, indent=1)
        fh.write("\n")
    write_index()
    print(f"  web  web/sets.json + web/index.html  ({len(SET_ORDER)} sets)")
    return _STATE


def bulk_presets(members, rows):
    """`--preset <set>-set` mappings, derived: one of each member + its bases.

    A two-part tile is two prints, so a themed print set carries the connector
    bases its surfaces need (counted, not hand-listed). `src/bulk.py` reads
    presets from its own table; this mapping is reported in web/sets.json for the
    bulk session to consume - it does not edit their file.
    """
    out = {}
    for setname in SET_ORDER:
        counts = {}
        for r in rows[setname]:
            counts[r["name"]] = counts.get(r["name"], 0) + 1
        for r in rows[setname]:
            if r["needs"]:
                counts[r["needs"]] = counts.get(r["needs"], 0) + 1
        out[f"{setname}-set"] = dict(sorted(counts.items()))
    return out


def _public():
    out = {"source": "src/sets.py", "sets": {}}
    for setname in SET_ORDER:
        meta = SET_META[setname]
        members = _STATE["members"][setname]
        out["sets"][setname] = {
            "title": meta["title"],
            "blurb": meta["blurb"],
            "glb": f"{setname}.glb",
            "readme": f"../sets/{setname}/README.md",
            "thumbnail": f"sets/{setname}.png",
            "members": _STATE["rows"][setname],
            "bulk_preset": _STATE["bulk"][f"{setname}-set"],
        }
    return out


def write_index():
    """web/index.html: one card per set, generated from the registry (R8.1)."""
    import html
    cards = []
    for setname in SET_ORDER:
        meta = SET_META[setname]
        n = len(_STATE["members"][setname])
        cards.append(f"""    <article class="card">
      <a class="shot" href="viewer_glb.html?m={setname}.glb">
        <img src="sets/{setname}.png" alt="{html.escape(meta['title'])} preview">
      </a>
      <div class="cardbody">
        <h2><a href="viewer_glb.html?m={setname}.glb">{html.escape(meta['title'])}</a>
          <span>{n} parts</span></h2>
        <p>{html.escape(meta['blurb'])}</p>
        <p class="meta">open <code>{setname}.glb</code> &middot;
          <a href="../sets/{setname}/README.md">parts list</a></p>
      </div>
    </article>""")
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>D&D 3D-Printable Maps - OpenForge-compatible tiles</title>
<style>
:root{{--bg:#14171b;--card:#1d2228;--ink:#e8edf2;--dim:#9aa6b2;--accent:#d8a657}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);
 font:15px/1.55 ui-sans-serif,system-ui,Segoe UI,Roboto,sans-serif}}
header{{max-width:1180px;margin:0 auto;padding:44px 20px 10px}}
h1{{font-size:30px;margin:0 0 6px;letter-spacing:-.01em}}
header p{{max-width:70ch;color:var(--dim);margin:4px 0}}
main{{max-width:1180px;margin:0 auto;padding:18px 20px 60px;
 display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:18px}}
.card{{display:flex;flex-direction:column;background:var(--card);color:inherit;
 border:1px solid #2a323b;border-radius:14px;overflow:hidden;
 transition:transform .12s ease,border-color .12s ease}}
.card:hover{{transform:translateY(-2px);border-color:var(--accent)}}
.card .shot{{display:block;background:#0f1216;border-bottom:1px solid #2a323b}}
.card img{{display:block;width:100%;aspect-ratio:3/2;object-fit:cover}}
.card h2 a{{color:inherit;text-decoration:none}}
.cardbody{{padding:14px 16px 16px}}
.card h2{{font-size:17px;margin:0 0 6px}}
.card h2 span{{float:right;font:600 11px/22px ui-monospace,Consolas,monospace;
 color:var(--dim);text-transform:uppercase;letter-spacing:.08em}}
.card p{{margin:0;color:var(--dim);font-size:13.5px}}
.card .meta{{margin-top:9px;font:12px/1.5 ui-monospace,Consolas,monospace}}
.card code{{color:var(--ink)}}
.card .meta a{{color:var(--accent)}}
footer{{max-width:1180px;margin:0 auto;padding:0 20px 48px;color:var(--dim);font-size:13px}}
a{{color:var(--accent)}}
</style>
</head>
<body>
<header>
  <h1>D&amp;D 3D-Printable Maps</h1>
  <p>Interlocking 3D-printable D&amp;D map tiles, compatible with the OpenForge
     2.0 magnetic+flex system. The first map is the <strong>Dwarven
     Vault</strong>. Every tile is two prints: a connector <strong>base</strong>
     plus a decorated <strong>surface</strong>.</p>
  <p>Pick a theme set to walk around it. Each set GLB is a catalogue: one part per
     node, so you can pick any piece in the viewer's part list.</p>
</header>
<main>
{chr(10).join(cards)}
</main>
<footer>
  Generated from <code>src/sets.py</code> by <code>src/build.py</code> - do not
  edit this file (R8.1). Rules: <a href="../docs/SETS.md">docs/SETS.md</a>.
  Connector spec: <a href="../docs/OPENFORGE-SPEC.md">docs/OPENFORGE-SPEC.md</a>.
</footer>
</body>
</html>
"""
    with open(os.path.join(WEB_DIR, "index.html"), "w", encoding="utf-8",
              newline="\n") as fh:
        fh.write(page)
    with open(os.path.join(WEB_DIR, ".nojekyll"), "w", encoding="utf-8") as fh:
        fh.write("")


# ---------------------------------------------------------------------- gates
def run_checks():
    """Completeness gate: every member in its set GLB, README and image dir.

    Runs inside `checks.run_checks()` after `write_all()`. A missing screenshot
    fails the build on purpose: a set is not done until a human can see the part.
    """
    import json
    import trimesh
    from checks import check

    if _STATE is None:
        raise ThemeError("sets.run_checks() called before sets.write_all()")

    for setname in SET_ORDER:
        names = _STATE["members"][setname]
        glb = os.path.join(WEB_DIR, f"{setname}.glb")
        readme = os.path.join(SETS_DIR, setname, "README.md")

        # 1. the GLB exists and carries exactly the derived members as nodes
        nodes = set()
        if os.path.exists(glb):
            scene = trimesh.load(glb)
            nodes = set(scene.geometry.keys())
        check(f"set {setname}: GLB has every member",
              os.path.exists(glb) and set(names) <= nodes,
              f"{len(names)} members, {len(nodes)} nodes" if nodes else "missing")

        # 2. the README lists every member (the row the generator writes)
        text = ""
        if os.path.exists(readme):
            with open(readme, encoding="utf-8") as fh:
                text = fh.read()
        missing = [n for n in names if f"| `{n}` |" not in text]
        check(f"set {setname}: README lists every member", not missing,
              f"{len(names)} rows" if not missing else "missing " + ", ".join(missing))

        # 3. every member has a screenshot on disk
        imgs = [os.path.join(SETS_DIR, setname, "img", f"{n}.png") for n in names]
        gone = [os.path.basename(p) for p in imgs
                if not (os.path.exists(p) and os.path.getsize(p) > 1024)]
        check(f"set {setname}: screenshot per member", not gone,
              f"{len(imgs)} images" if not gone else "missing " + ", ".join(gone))

        # 3b. every GENERATED member has its print STL in this set's folder. An
        #    imported OpenForge piece is a reference file (assets/openforge/),
        #    not our print file, so it is exempt.
        from stlpaths import stlp
        generated = [n for n in names if n not in imported_labels()]
        no_stl = [n for n in generated
                  if not os.path.isfile(stlp(f"{n}.stl", create=False))]
        check(f"set {setname}: STL sits in sets/{setname}/stl/", not no_stl,
              f"{len(generated)} STLs" if not no_stl
              else "missing " + ", ".join(sorted(no_stl)))

    # 4. the landing page is generated and its links resolve
    idx = os.path.join(WEB_DIR, "index.html")
    page = ""
    if os.path.exists(idx):
        with open(idx, encoding="utf-8") as fh:
            page = fh.read()
    links_ok = all(f'href="viewer_glb.html?m={s}.glb"' in page for s in SET_ORDER)
    targets_ok = all(os.path.exists(os.path.join(WEB_DIR, f"{s}.glb"))
                     for s in SET_ORDER)
    thumbs_ok = all(os.path.exists(os.path.join(WEB_DIR, "sets", f"{s}.png"))
                    for s in SET_ORDER)
    check("landing page links every set GLB", links_ok and targets_ok)
    check("landing page has a thumbnail per set", thumbs_ok)

    # 5. every registry name landed in exactly one set
    all_names = [n for s in SET_ORDER for n in _STATE["members"][s]]
    check("every part belongs to exactly one set",
          len(all_names) == len(set(all_names)),
          f"{len(all_names)} members in {len(SET_ORDER)} sets")

    # 5b. ONE canonical print file per part: `stlpaths.stlp` is the only route,
    #     so every generated member's STL lives in its set folder and nowhere
    #     else. A copy left behind (or an STL in the wrong set's folder, e.g. a
    #     retired part) fails; the documented unscoped fallback `stl/misc/` is
    #     reported, never counted as a set location.
    from stlpaths import FALLBACK_DIR, stlp
    canonical = {os.path.normcase(stlp(f"{n}.stl", create=False)): n
                 for s in SET_ORDER for n in _STATE["members"][s]
                 if n not in imported_labels()}
    # `bulk/` holds generated plate runs (sets/<set>/bulk/<run>/): derived,
    # gitignored plate files, not per-part canonical STLs.
    skip_dirs = {"tmp", "exports", ".git", ".venv", ".cache", "assets",
                 "node_modules", "bulk"}
    on_disk = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        on_disk += [os.path.normcase(os.path.join(dirpath, fn))
                    for fn in filenames if fn.lower().endswith(".stl")]
    fallback = os.path.normcase(FALLBACK_DIR) + os.sep
    unscoped = [p for p in on_disk
                if p not in canonical and p.startswith(fallback)]
    orphans = [p for p in on_disk
               if p not in canonical and p not in unscoped]
    check("every STL sits at its one canonical set location (no copy, no orphan)",
          not orphans,
          f"{len(canonical)} expected, {len(on_disk)} on disk, "
          f"{len(orphans)} orphan"
          + (f" ({', '.join(os.path.relpath(p, ROOT) for p in orphans[:3])})"
             if orphans else "")
          + (f", {len(unscoped)} unscoped under stl/misc/" if unscoped else ""))

    with open(os.path.join(WEB_DIR, "sets.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    check("web/sets.json matches the registry",
          all(len(data["sets"][s]["members"]) == len(_STATE["members"][s])
              for s in SET_ORDER))

    # 6. the generic "contract-identical to" column is the live comparison, not a
    #    hand-kept map: recompute it from the as-built meshes and the imported
    #    reference files, then require both the row data and the README cell to
    #    agree. A claim the comparison rejects (or a missing match) fails (R8.1).
    import build
    import build_openforge
    names = _STATE["members"]["generic"]
    generated = [n for n in names if n in build.BASES]
    imported = {}
    for fn, label in build_openforge.IMPORTS:
        path = os.path.join(ROOT, "assets", "openforge", fn)
        if os.path.exists(path):
            imported[label] = trimesh.load(path, force="mesh")
    generic = {n: build.BASES[n]() for n in generated}
    derived = {n: build_openforge.reference_for(m, imported)
               for n, m in generic.items()}
    claimed = {r["name"]: r for r in _STATE["rows"]["generic"]}

    readme = os.path.join(SETS_DIR, "generic", "README.md")
    text = ""
    if os.path.exists(readme):
        with open(readme, encoding="utf-8") as fh:
            text = fh.read()

    def _row(name):
        return next((ln for ln in text.splitlines()
                     if ln.startswith(f"| `{name}` |")), "")

    for name in sorted(derived):
        want = derived[name]
        r = claimed[name]
        cell = f"`{want}`" if want else "— ours, no reference part"
        ok = (not r["imported"] and r["reference"] == want
              and (want is None
                   or build_openforge.contract_match(generic[name],
                                                     imported[want]))
              and cell in _row(name))
        check(f"generic {name}: contract-identical to "
              f"{want or 'no imported reference part'}",
              ok,
              f"comparison {want!r}, table {r['reference']!r}"
              + ("" if cell in _row(name) else ", README cell missing"))

    # 7. ONE catalogue, no duplicates: the imported twin of a generated frame is
    #    not listed, and every other imported piece is. Both halves come from the
    #    same contract comparison (`reference_for`), never a hand list.
    twins = {v for v in derived.values() if v}
    listed = {n for n in names if n in imported}
    dupes = sorted(listed & twins)
    check("generic lists no imported twin of a generated frame", not dupes,
          ", ".join(dupes) or f"{len(generated)} generated, no duplicates")
    check("every imported piece is catalogued unless its twin is generated",
          set(imported) <= listed | twins,
          f"{len(listed)} imported rows + {len(twins)} generated twins "
          f"= {len(imported)}")
    check("generic is both halves of the connector catalogue",
          bool(generated) and bool(listed),
          f"{len(generated)} generated + {len(listed)} imported")
    for name in sorted(listed):
        r = claimed[name]
        check(f"generic {name}: marked as an imported reference", r["imported"],
              f"README cell {'present' if '— imported, no generated twin' in _row(name) else 'MISSING'}")

    # the imported pieces are the reference: each must itself carry the measured
    # socket spec (one per inch of perimeter), so the comparison is against a
    # conforming reference, not a stale file (R7.12/R8.1).
    for label, im in sorted(imported.items()):
        got = len(build_openforge.socket_centres(im))
        want = int(round(2 * (im.extents[0] + im.extents[1]) / P.SOCKET_PITCH))
        check(f"imported {label}: one flex socket per inch of perimeter ({want})",
              got == want, f"{got} sockets")

    # the retired duplicate wall family must not come back
    retired = [n for n in _STATE["members"]["template"]
               if n.startswith("swall_")]
    check("retired swall_* wall surfaces are gone (one template_wall family)",
          not retired, ", ".join(retired) or "none")
