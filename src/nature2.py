"""Compatibility shim - the nature2 floors live with their set:
`sets/nature2/src/nature2.py`.

Executed in this module's globals so `nature2.floor_*.__module__ == "nature2"`:
`src/sets.py` reads a builder's module to derive its theme (`MODULE_RULES`).
"""
import os

_REAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "sets", "nature2", "src", "nature2.py")

with open(_REAL, encoding="utf-8") as _fh:
    exec(compile(_fh.read(), _REAL, "exec"))
