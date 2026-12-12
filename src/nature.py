"""Compatibility shim - the nature kit lives with its set: `sets/nature/src/nature.py`.

The real module is executed **in this module's globals**, so
`nature.floor_dirt.__module__ == "nature"`: `src/sets.py` reads a builder's
module to derive its theme (`MODULE_RULES`), and `build.py`, `checks.py` and the
verifier keep importing `nature` unchanged. Pushing a new import root through
every module would risk the build for no gain (docs/SETS.md).
"""
import os

_REAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "sets", "nature", "src", "nature.py")

with open(_REAL, encoding="utf-8") as _fh:
    exec(compile(_fh.read(), _REAL, "exec"))
