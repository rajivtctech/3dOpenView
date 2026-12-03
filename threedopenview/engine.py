# SPDX-License-Identifier: GPL-3.0-or-later
"""The one place that talks to libf3d (SPEC 6). Everything else goes through here.

Lessons from M0 encoded here:
- keep a Python reference to the f3d.Engine: its window/options die with it;
- libf3d option setters do not validate, so `validate()` checks enum and range first;
- never change OpenGL state around F3D's rendering (SPEC 5.5).
"""
from __future__ import annotations

from pathlib import Path

import f3d

from . import catalogue

MIN_F3D = (4, 0, 1)

# SPEC F-2a: files open Z-up, except formats that are Y-up by specification/usual exporters.
Y_UP_EXTENSIONS = {".gltf", ".glb", ".usd", ".usda", ".usdc", ".usdz", ".fbx", ".vrm",
                   ".wrl", ".vrml", ".x3d", ".dae", ".obj"}


def version_tuple(v: str = f3d.__version__) -> tuple[int, ...]:
    return tuple(int(p) for p in v.split(".")[:3] if p.isdigit())


def check_version() -> str | None:
    """Return an error message if the installed libf3d is too old, else None."""
    if version_tuple() < MIN_F3D:
        need = ".".join(map(str, MIN_F3D))
        return f"3dOpenView needs F3D {need} or newer; found {f3d.__version__}."
    return None


def default_up(path: str | Path | None) -> str:
    return "+Y" if path and Path(path).suffix.lower() in Y_UP_EXTENSIONS else "+Z"


def create_external(get_proc_address) -> f3d.Engine:
    return f3d.Engine.create_external(get_proc_address)


class InvalidValue(ValueError):
    pass


def validate(name: str, value) -> None:
    """Check a value against the catalogue's enum/range before giving it to libf3d."""
    facts = catalogue.f3d_facts()["libf3d_options"].get(name)
    if facts is None:
        raise InvalidValue(f"unknown F3D option {name!r}")
    if facts.get("enum") and value not in facts["enum"]:
        raise InvalidValue(f"{name} must be one of {', '.join(facts['enum'])}; got {value!r}")
    rng = facts.get("range")
    if rng and isinstance(value, (int, float)) and not isinstance(value, bool):
        if not rng["min"] <= value <= rng["max"]:
            raise InvalidValue(f"{name} must be between {rng['min']} and {rng['max']}; got {value}")


def set_option(engine: f3d.Engine, name: str, value) -> None:
    validate(name, value)
    engine.options[name] = value
