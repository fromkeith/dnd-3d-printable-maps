"""Route a bare STL name to its set's folder: `sets/<set>/stl/<name>.stl`.

    writers:  mesh.export(stlp("floor_plain.stl"))   -> sets/dwarven/stl/floor_plain.stl
    readers:  load(stlp("floor_plain.stl"))          -> same path

The set is the one `src/sets.py` derives from the part registries - the SAME
derivation the catalogue, the README table and the completeness gate use - so a
part has exactly one canonical print file and there is no second path list to
drift (R8.1). `build.py`, `build_templates.py`, `bulk.py` and the readers all
follow this one function.

A name that is not a set member (a demo, a one-off probe, anything unscoped)
falls back to `stl/misc/`, kept as an explicitly non-canonical scratch area; the
build gate reports such files as orphans so a real part never lands there.
"""
import os

# Repo root = parent of src/. Adjust if you keep stlpaths.py elsewhere.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETS_DIR = os.path.join(ROOT, "sets")
STL_DIR = os.path.join(ROOT, "stl")        # fallback only: stl/misc/
FALLBACK_DIR = os.path.join(STL_DIR, "misc")
WEB_DIR = os.path.join(ROOT, "web")        # serve.py can `from stlpaths import WEB_DIR`
EXPORT_DIR = os.path.join(ROOT, "exports")

_THEMES = {}


def _stem(name):
    base = os.path.basename(name)
    return base[:-4] if base.lower().endswith(".stl") else base


def _registries():
    """(PARTS, BASES) from the one live `build` module, never a second copy.

    `python src/build.py` runs the registries as `__main__`; importing `build`
    there would create a second module with a second PARTS dict (and a second
    set of lambda builders), so whichever copy is already loaded is the one used.
    """
    import sys
    mod = sys.modules.get("build")
    if mod is None:
        main = sys.modules.get("__main__")
        mod = main if hasattr(main, "PARTS") and hasattr(main, "BASES") else None
    if mod is None:
        import importlib
        mod = importlib.import_module("build")
    return mod.PARTS, mod.BASES


def theme_of(name):
    """The set a part name belongs to, or None if it is not a set member.

    Derived by `src/sets.py` from the live registries (`build.PARTS` /
    `build.BASES`, the import manifest, the prefix rules), never by a path
    table. Raises nothing: an underivable name is merely unscoped.
    """
    stem = _stem(name)
    if stem in _THEMES:
        return _THEMES[stem]
    import sets
    parts, bases = _registries()
    try:
        builder = parts.get(stem) or bases.get(stem)
        theme = sets.derive_theme(stem, builder,
                                  imported=stem in sets.imported_labels())
    except sets.ThemeError:
        theme = None
    _THEMES[stem] = theme
    return theme


def stlp(name, create=True):
    """sets/<set>/stl/<name>, creating the dir. Use for every STL export and load.

    `create=False` is for gates: they must report a missing folder, not make it.
    """
    theme = theme_of(name)
    d = os.path.join(SETS_DIR, theme, "stl") if theme else FALLBACK_DIR
    if create:
        os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)


def webpath(name):
    """web/<name> (viewer_glb.html, assembly.glb, assembly_dims.json), creating web/."""
    os.makedirs(WEB_DIR, exist_ok=True)
    return os.path.join(WEB_DIR, name)


def exportpath(name):
    """exports/<name> (Bambu .3mf plates), creating exports/."""
    os.makedirs(EXPORT_DIR, exist_ok=True)
    return os.path.join(EXPORT_DIR, name)


def rootpath(*parts):
    """Anything else, relative to the repo root."""
    return os.path.join(ROOT, *parts)
