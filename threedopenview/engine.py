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


# What 3dOpenView starts with where it differs from libf3d's defaults. "Reset" returns
# here; the command bar still compares with F3D's own defaults so the command reproduces
# the view. scene.up_direction is per file: see default_up().
APP_DEFAULTS = {
    "ui.axis": True,
    "render.grid.enable": True,
    "render.effect.antialiasing.mode": "fxaa",
}


# libf3d 4.0.1 bug: with the grid on, live changes to normal glyphs do not show until the
# scene is rebuilt (a reload or a grid toggle). 3dOpenView reloads, keeping the camera.
# See tools/visual_check.py; to be reported upstream.
RELOAD_TO_APPLY = {"model.normal_glyphs.enable", "model.normal_glyphs.scale"}


def needs_reload(setting) -> bool:
    return bool(setting.on_load) or setting.key in RELOAD_TO_APPLY


# libf3d 4.0.1: unsetting these leaves the last value in effect; drawing one frame with
# this value first, then unsetting, returns to the model's own value.
UNSET_VIA = {"scene.camera.orthographic": False}


# Options needing an optional F3D module (Engine.get_lib_info().modules).
NEEDS_MODULE = {"render.raytracing.": "Raytracing"}


def missing_module(name: str) -> str | None:
    """The F3D module an option needs but this build lacks, else None."""
    import f3d
    for prefix, module in NEEDS_MODULE.items():
        if name.startswith(prefix):
            if not f3d.Engine.get_lib_info().modules.get(module, False):
                return module
    return None


def reader_names() -> list[str]:
    """Names accepted by scene.force_reader (from the readers this F3D build has)."""
    import f3d
    return sorted({r.name for r in f3d.Engine.get_readers_info()}, key=str.lower)


def filename_info(files: list[str]) -> str:
    """What the f3d program shows as the filename overlay (libf3d leaves it to the host)."""
    from pathlib import Path
    name = Path(files[0]).name
    return name if len(files) == 1 else f"{name} + {len(files) - 1} more"


def default_up(path: str | Path | None) -> str:
    return "+Y" if path and Path(path).suffix.lower() in Y_UP_EXTENSIONS else "+Z"


def create_external(get_proc_address) -> f3d.Engine:
    return f3d.Engine.create_external(get_proc_address)


class InvalidValue(ValueError):
    pass


def validate(name: str, value):
    """Check a value against the catalogue's type, enum and range before giving it to
    libf3d (whose setters do not validate). Returns the value, an integral float given
    for an int option becoming an int."""
    facts = catalogue.f3d_facts()["libf3d_options"].get(name)
    if facts is None:
        raise InvalidValue(f"unknown F3D option {name!r}")
    t = facts["type"]
    if t == "bool" and not isinstance(value, bool):
        raise InvalidValue(f"{name} must be true or false; got {value!r}")
    if t == "int":
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidValue(f"{name} must be a whole number; got {value!r}")
    if t in ("double", "ratio"):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise InvalidValue(f"{name} must be a number; got {value!r}")
        value = float(value)
    if facts.get("enum") and value not in facts["enum"]:
        raise InvalidValue(f"{name} must be one of {', '.join(facts['enum'])}; got {value!r}")
    rng = facts.get("range")
    if rng and isinstance(value, (int, float)) and not isinstance(value, bool):
        if not rng["min"] <= value <= rng["max"]:
            raise InvalidValue(f"{name} must be between {rng['min']} and {rng['max']}; got {value}")
    return value


def set_option(engine: f3d.Engine, name: str, value) -> None:
    value = validate(name, value)
    try:
        engine.options[name] = value
    except TypeError as exc:  # a type the binding refuses
        raise InvalidValue(f"{name}: {exc}") from exc
