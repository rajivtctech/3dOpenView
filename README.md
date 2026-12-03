# 3dOpenView

A graphical front end for the [F3D](https://f3d.app) 3D viewer: every F3D setting as a
labelled control, a live F3D viewport, and the equivalent `f3d` command for whatever you set.

Status: early development. M0 (F3D inside a Qt window on Linux and Windows) and M1 (app
shell, catalogue of all 151 F3D settings with help, Basic/Standard/Expert levels) are done.
See `SPEC.md` for the specification and plan.

Licence: GNU GPL v3.0 or later (`LICENSE`). F3D is a separate project (BSD-3-Clause);
3dOpenView uses it through the official `f3d` Python package and is not affiliated with it.

## Run from source

    python3 -m venv .venv
    .venv/bin/pip install -e .[test]
    .venv/bin/3dopenview tests/data/lblock.stl

## Develop

    .venv/bin/python -m pytest              # tests (offscreen)
    .venv/bin/python tools/gen_catalogue.py # regenerate the option catalogue after an F3D upgrade
