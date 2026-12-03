# 3dOpenView

A graphical front end for the [F3D](https://f3d.app) 3D viewer. Every F3D setting is a
labelled control with help, the model is shown live, and the bar at the bottom always holds
the equivalent `f3d` command, which also works the other way round: paste a command and the
window takes on that state.

- Opens what F3D opens: STL, OBJ, PLY, 3MF, glTF/GLB, STEP, IGES, FBX, DAE, VTK, point
  clouds and more (47 3D formats in the standard build).
- Basic / Standard / Expert levels; all 151 F3D settings with plain-language help.
- F3D settings files (JSON) and presets that also work with the plain `f3d` program.
- Save Image at any size (transparent background, named camera views), batch rendering of
  whole folders, turntables.
- Can be made the default viewer for 3D files on Linux and Windows
  (*Settings › Default 3D Viewer…*).

Status: 1.0. The **User Guide** (beginner to expert) is in `docs/user-guide/`: [read it online](docs/user-guide/USER_GUIDE.md), or as PDF (A4, A5, B5) from the release page. It is also inside the program (Help › User Guide, F1). `SPEC.md` holds the specification; `CHANGELOG.md` the changes.

Licence: GNU GPL v3.0 or later (`LICENSE`). F3D (BSD-3-Clause) is a separate project;
3dOpenView uses it through the official `f3d` Python package and is not affiliated with it.

## Install

Download a build from the [Releases](https://github.com/rajivtctech/3dOpenView/releases) page:

- **Windows 10/11 (64-bit):** unzip and run `3dOpenView\3dopenview.exe`.
- **Linux x86-64 (glibc 2.35+, e.g. Ubuntu 22.04 or newer):** unpack, then
  `./install.sh` (or `./install.sh --default` to make it the default 3D viewer).
  `./uninstall.sh` removes it.

Check an installation with `3dopenview --self-test` (Windows:
`3dopenview.exe --self-test report.txt`).

## Run from source

    python3 -m venv .venv
    .venv/bin/pip install -e .[test]
    .venv/bin/3dopenview tests/data/lblock.stl

Python 3.12 or newer.

## Develop

    .venv/bin/python -m pytest                  # tests (most run offscreen)
    .venv/bin/python tools/gen_catalogue.py     # regenerate the option catalogue after an F3D upgrade
    .venv/bin/pyinstaller --clean --noconfirm packaging/3dopenview.spec   # folder build in dist/
    .venv/bin/python docs/tools/gen_reference.py   # refresh the guide's reference chapters
    QT_QPA_PLATFORM=offscreen .venv/bin/python docs/tools/make_screenshots.py   # guide pictures
    docs/user-guide/build_guide.sh                 # guide HTML + PDFs (needs pandoc, WeasyPrint)

`upstream/` holds plain-libf3d reproducers for the F3D behaviours 3dOpenView works around.
