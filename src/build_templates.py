"""Compatibility shim - the template surfaces live with their set:
`sets/template/src/build_templates.py`.

The real module is executed **in this module's globals**, so it keeps the module
name `build_templates` (the registry walk in `src/sets.py` imports it by that
name), `python src/build_templates.py` still runs its fit gate, and nothing else
changes. Pushing a new import root through every module would risk the build for
no gain (docs/SETS.md).
"""
import os

_REAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "sets", "template", "src", "build_templates.py")

with open(_REAL, encoding="utf-8") as _fh:
    exec(compile(_fh.read(), _REAL, "exec"))
