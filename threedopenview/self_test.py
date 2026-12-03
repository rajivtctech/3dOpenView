# SPDX-License-Identifier: GPL-3.0-or-later
"""`3dopenview --self-test [REPORT]`: check an installed build works (SPEC F-11).

Used by the release workflow on each platform and to check a build on a user's machine.
It touches nothing outside a temporary folder. The report goes to REPORT if given (a
windowed Windows build has no console) and to stdout when there is one. Exit code 0 when
every check passes.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path


def _checks(tmp: Path) -> list[tuple[str, bool, str]]:
    out: list[tuple[str, bool, str]] = []

    def check(name, fn):
        try:
            ok, detail, value = fn()
        except Exception as e:  # noqa: BLE001 — report every failure, keep going
            ok, detail, value = False, f"{type(e).__name__}: {e}", None
            if sys.stderr:
                traceback.print_exc(file=sys.stderr)
        out.append((name, ok, detail))
        return value

    def versions():
        from .help_ui import diagnostics
        return True, diagnostics().replace("\n", "; "), None

    check("versions", versions)

    def settings():
        from . import catalogue, config
        n = len(catalogue.settings())
        missing = [s.key for s in catalogue.settings() if s.key not in catalogue.help_entries()]
        presets = config.list_presets(tmp / "no-user-presets")
        for _name, path, _b in presets:
            config.read(path)
        ok = n > 100 and not missing and len(presets) >= 3
        return ok, f"{n} settings, help for all{'' if not missing else f' but {missing[:3]}'}, " \
                   f"{len(presets)} presets", None

    check("settings and help", settings)

    def formats():
        from .integration import file_types
        types = file_types()
        return len(types) > 20, f"{len(types)} 3D file types (e.g. " \
            + ", ".join(t.ext for t in types[:8]) + ")", None

    check("file formats", formats)

    def worker():
        from . import render
        from .help_ui import SAMPLE
        job = render.make_job([{"files": [str(SAMPLE)], "out": "sample"}], size=(320, 240),
                              options={"render.show_edges": True}, out_dir=tmp,
                              view="isometric")
        jf = tmp / "job.json"
        jf.write_text(json.dumps(job), encoding="utf-8")
        prog, args = render.worker_command(str(jf))
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        r = subprocess.run([prog, *args], capture_output=True, text=True, timeout=180,
                           creationflags=flags)
        png = tmp / "sample.png"
        if r.returncode != 0 or not png.exists():
            tail = (r.stderr.strip().splitlines() or [""])[-1]
            return False, f"exit {r.returncode}; {tail[:200]}", None
        return True, f"offscreen render through the worker: {png.stat().st_size} bytes", png

    png = check("render worker", worker)

    def window():
        from PySide6.QtCore import QCoreApplication, QEvent, QSettings
        from PySide6.QtGui import QImage
        from PySide6.QtWidgets import QApplication

        from . import modelinfo
        from .app import MainWindow
        from .help_ui import SAMPLE
        from .viewport import set_default_surface_format

        if QApplication.instance() is None:
            set_default_surface_format()
        app = QApplication.instance() or QApplication([sys.argv[0]])
        modelinfo.LogHub.get()
        win = MainWindow(QSettings(str(tmp / "settings.ini"), QSettings.Format.IniFormat))
        loaded = []
        win.viewport.fileLoaded.connect(loaded.append)
        try:
            win.resize(1280, 800)
            win.show()
            deadline = time.monotonic() + 60
            while win.viewport.engine is None and time.monotonic() < deadline:
                app.processEvents()
                win.viewport.grabFramebuffer()
            if win.viewport.engine is None:
                return False, "the 3D view did not start (no usable OpenGL 3.2?)", None
            for _ in range(3):
                app.processEvents()
                empty = win.viewport.grabFramebuffer()
            win.open_sample()           # through the command bar, as the welcome button does
            while not loaded and time.monotonic() < deadline:
                app.processEvents()
                win.viewport.grabFramebuffer()
                time.sleep(0.01)
            if not loaded:
                return False, "the sample model did not load", None
            for _ in range(5):              # a few frames: the camera fits after loading
                app.processEvents()
                img = win.viewport.grabFramebuffer()
            if os.environ.get("THREEDOPENVIEW_SELFTEST_SHOT"):
                img.save(os.environ["THREEDOPENVIEW_SELFTEST_SHOT"])
            pts = [(x, y) for x in range(0, img.width(), 7) for y in range(0, img.height(), 7)]
            changed = sum(1 for x, y in pts if img.pixel(x, y) != empty.pixel(x, y))
            gl = win.viewport.gl_info or {}
            share = changed / max(1, len(pts))
            return share > 0.05, f"sample model drawn ({share:.0%} of the view changed); " \
                f"OpenGL {gl.get('gl_version')} · {gl.get('renderer')}", None
        finally:
            win.close()
            win.deleteLater()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    check("main window", window)

    def picture():
        from PySide6.QtGui import QImage
        if png is None:
            return False, "no image from the render worker", None
        img = QImage(str(png))
        colours = {img.pixel(x, y) for x in range(0, img.width(), 11)
                   for y in range(0, img.height(), 11)}
        return (img.width(), img.height()) == (320, 240) and len(colours) > 20, \
            f"{img.width()}×{img.height()}, {len(colours)} colours sampled", None

    check("rendered image", picture)

    def settings_file():
        from . import config
        p = tmp / "s.json"
        blocks = [config.Block(options={"edges": True, "anti-aliasing": "fxaa"})]
        config.write(p, blocks)
        back = config.read(p)
        return back[0].options == blocks[0].options, "write and read back an F3D settings " \
            "file", None

    check("settings file", settings_file)

    def default_viewer():
        from .integration import file_types, launch_command, windows_plan
        cmd = launch_command()
        plan = windows_plan(cmd, [t.ext for t in file_types()])
        return bool(plan), f"start command {cmd[0]}; registration plan of {len(plan)} " \
            "entries (nothing written)", None

    check("default-viewer plan", default_viewer)
    return out


def main(argv: list[str]) -> int:
    report = Path(argv[0]) if argv else None
    with tempfile.TemporaryDirectory(prefix="3dopenview-selftest-") as d:
        try:
            results = _checks(Path(d))
        except Exception:  # noqa: BLE001
            results = [("self-test", False, traceback.format_exc())]
    lines = [f"{'PASS' if ok else 'FAIL'}  {name}: {detail}" for name, ok, detail in results]
    passed = all(ok for _, ok, _ in results)
    lines.append("RESULT: " + ("PASS" if passed else "FAIL"))
    text = "\n".join(lines) + "\n"
    if report is not None:
        report.write_text(text, encoding="utf-8")
    if sys.stdout is not None:
        sys.stdout.write(text)
        sys.stdout.flush()
    else:
        try:
            os.write(1, text.encode())
        except OSError:
            pass
    return 0 if passed else 1
