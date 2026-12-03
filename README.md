# 3dOpenView

A graphical front end for the [F3D](https://f3d.app) 3D viewer: every F3D setting as a
labelled control, a live F3D viewport, and the equivalent `f3d` command for whatever you set.

Status: early development (M0 done: F3D renders inside a PySide6 window on Linux Wayland,
X11 and Windows). See `SPEC.md` for the specification and plan.

Licence: GNU GPL v3.0 or later (`LICENSE`). F3D is a separate project (BSD-3-Clause);
3dOpenView uses it through the official `f3d` Python package and is not affiliated with it.

## Try the M0 spike

    python3 -m venv .venv
    .venv/bin/pip install f3d PySide6
    .venv/bin/python spike/m0_viewport.py tests/data/lblock.stl
