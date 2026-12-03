#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Visual check (SPEC M2 exit check): on a real display, change every F3D option through
the same controller the panels use, and confirm the 3D view changes.

Each option is tried on a model, with companion settings and a camera that let it show
(colour maps need data colouring on, point sprites need a sprite type …). Options that by
nature do not change a still picture are listed with the reason.

    .venv/bin/python tools/visual_check.py OUTDIR

Writes OUTDIR/visual_check.json and a PNG for each option that failed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QSettings, QTimer  # noqa: E402
from PySide6.QtGui import QColor, QImage, QPainter, QLinearGradient  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from threedopenview import catalogue, modelinfo  # noqa: E402
from threedopenview import engine as eng  # noqa: E402
from threedopenview.app import MainWindow  # noqa: E402
from threedopenview.controls import Text  # noqa: E402
from threedopenview.viewport import set_default_surface_format  # noqa: E402

DATA = ROOT / "tests" / "data"
WAVY, ANIM = DATA / "wavy_arrays.vtk", DATA / "slide_anim.gltf"
POINTS, VOLUME, LBLOCK = DATA / "spiral_points.vtk", DATA / "ball_volume.vtk", DATA / "lblock.stl"

SHADER = "vec4 pixel(vec2 uv) { return vec4(1.0 - texture(source, uv).rgb, 1.0); }"
FONT_CANDIDATES = ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                   "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
                   "C:/Windows/Fonts/timesbd.ttf"]

SCIVIS = {"model.coloring": "scivis", "model.scivis.array_name": Text("temperature")}

# key: (model, companion settings, value to try, camera)
#   value None = pick a non-default automatically; camera "below" looks from underneath.
CASES: dict[str, tuple] = {
    # with no array chosen F3D picks one itself (region, here), so start from another
    "model.scivis.array_name": (WAVY, SCIVIS, Text("region"), None),
    "model.scivis.component": (WAVY, {"model.coloring": "scivis",
                                      "model.scivis.array_name": Text("velocity")}, 1, None),
    "model.scivis.field": (WAVY, {"model.coloring": "scivis",
                                  "model.scivis.array_name": Text("region")}, "points", None),
    "model.scivis.colormap": (WAVY, SCIVIS, Text("0,red,1,blue"), None),
    "model.scivis.discretization": (WAVY, SCIVIS, 3, None),
    "model.scivis.range": (WAVY, SCIVIS, Text("25,26"), None),
    "ui.scalar_bar": (WAVY, SCIVIS, True, None),
    "model.scivis.opacity_map": (VOLUME, {"model.volume.enable": True,
                                          "model.coloring": "scivis"}, Text("0,1,1,0"), None),
    "model.volume.enable": (VOLUME, {"model.coloring": "scivis"}, True, None),
    "model.volume.inverse": (VOLUME, {"model.volume.enable": True,
                                      "model.coloring": "scivis"}, True, None),
    "model.normal_glyphs.scale": (WAVY, {"model.normal_glyphs.enable": True}, 3.0, None),
    "model.point_sprites.type": (POINTS, {}, "sphere", None),
    "model.point_sprites.size": (POINTS, {"model.point_sprites.type": "sphere"}, 40.0, None),
    "model.point_sprites.absolute_size": (POINTS, {"model.point_sprites.type": "sphere"},
                                          True, None),
    "render.point_size": (POINTS, {}, 8.0, None),
    "render.line_width": (WAVY, {"render.show_edges": True}, 6.0, None),
    "render.backface_type": (WAVY, {}, "hidden", "below"),
    "render.grid.subdivisions": (WAVY, {}, 2, None),
    "render.effect.final_shader": (WAVY, {}, Text(SHADER), None),
    "render.hdri.file": (WAVY, {"render.background.skybox": "enabled"}, "@HDRI", None),
    "render.hdri.ambient": (WAVY, {"render.hdri.file": "@HDRI"}, True, None),
    "render.background.skybox": (WAVY, {"render.hdri.file": "@HDRI"}, "enabled", None),
    "render.background.blur_coc": (WAVY, {"render.hdri.file": "@HDRI",
                                          "render.background.skybox": "blurred"}, 80.0, None),
    "ui.hdri_filename": (WAVY, {"render.hdri.file": "@HDRI"}, True, None),
    "model.matcap.texture": (WAVY, {}, "@TEX", None),
    "model.color.texture": (WAVY, {}, "@TEX", None),
    "model.material.texture": (WAVY, {}, "@TEX", None),
    "model.emissive.texture": (WAVY, {}, "@TEX", None),
    "model.emissive.factor": (WAVY, {"model.emissive.texture": "@TEX"}, Text("0.2,0.2,0.2"), None),
    "ui.scale": (WAVY, {"ui.filename": True}, 2.0, None),
    "model.textures_transform": (WAVY, {"model.color.texture": "@TEX"}, Text("scale: 3"), None),
    "model.checkerboard.enable": (WAVY, {}, True, None),
    "ui.font_file": (WAVY, {"ui.filename": True}, "@FONT", None),
    "ui.font_color": (WAVY, {"ui.filename": True}, [1.0, 0.0, 0.0], None),
    "ui.backdrop.color": (WAVY, {"ui.filename": True}, [1.0, 0.0, 0.0], None),
    "ui.backdrop.opacity": (WAVY, {"ui.filename": True}, 1.0, None),
    "ui.filename_info": (WAVY, {"ui.filename": True}, Text("Another name entirely"), None),
    "ui.scene_hierarchy.max_width": (ANIM, {"ui.scene_hierarchy.enable": True}, 60, None),
    "ui.animation_progress": (ANIM, {"scene.animation.autoplay": True}, "advanced", None),
    "ui.animation_progress_color": (ANIM, {"scene.animation.autoplay": True,
                                           "ui.animation_progress": "default"}, [1.0, 0.0, 0.0], None),
    "scene.animation.autoplay": (ANIM, {}, True, None),
    "scene.camera.index": (ANIM, {}, 0, None),
}

NO_STILL_PICTURE = {
    "interactor.invert_zoom": "changes mouse wheel behaviour",
    "interactor.style": "changes mouse rotation behaviour",
    "scene.skip_content_check": "affects which reader opens a file",
    "scene.force_reader": "chooses which reader opens a file (same picture when it is the "
                          "reader F3D would pick anyway)",
    "scene.animation.speed_factor": "changes playback speed (timing, not a still frame)",
    "scene.animation.indices": "chooses among several animations (test model has one)",
    "ui.loader_progress": "shown only while a file is loading",
    "ui.loader_progress_color": "shown only while a file is loading",
    "ui.notifications.enable": "shown after keyboard actions",
    "ui.notifications.show_bindings": "shown after keyboard actions",
    "ui.drop_zone.show_logo": "drop zone shows only when nothing is loaded",
    "ui.drop_zone.custom_binds": "drop zone shows only when nothing is loaded",
    "ui.dpi_aware": "differs only on HiDPI screens",
}

NEEDS_OTHER_DATA = {
    "model.normal.texture": "normal maps need per-vertex tangents; the test models have none",
    "model.normal.scale": "scales a normal map (see model.normal.texture)",
    "render.armature.enable": "needs a rigged (skinned) model; the test models have none",
}


def find_font() -> str | None:
    return next((f for f in FONT_CANDIDATES if Path(f).exists()), None)


def make_images(out: Path) -> dict[str, str]:
    tex = QImage(256, 256, QImage.Format.Format_RGB32)
    p = QPainter(tex)
    g = QLinearGradient(0, 0, 256, 256)
    g.setColorAt(0, QColor("#d03030"))
    g.setColorAt(1, QColor("#30a0ff"))
    p.fillRect(0, 0, 256, 256, g)
    for i in range(0, 256, 32):
        p.fillRect(i, 0, 8, 256, QColor("#ffffff"))
    p.end()
    tex.save(str(out / "tex.png"))
    normal = QImage(256, 256, QImage.Format.Format_RGB32)
    for y in range(256):
        for x in range(256):
            nx = 128 + int(100 * ((x // 16) % 2 * 2 - 1))
            normal.setPixelColor(x, y, QColor(nx, 128, 200))
    normal.save(str(out / "normal.png"))
    hdri = QImage(512, 256, QImage.Format.Format_RGB32)
    p = QPainter(hdri)
    g = QLinearGradient(0, 0, 0, 256)
    g.setColorAt(0, QColor("#4080ff"))
    g.setColorAt(0.5, QColor("#ffffff"))
    g.setColorAt(1, QColor("#806040"))
    p.fillRect(0, 0, 512, 256, g)
    p.fillRect(100, 40, 40, 40, QColor("#ffff00"))
    p.end()
    hdri.save(str(out / "hdri.png"))
    return {"@TEX": str(out / "tex.png"), "@NORMAL": str(out / "normal.png"),
            "@HDRI": str(out / "hdri.png"), "@FONT": find_font() or ""}


def main() -> int:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "visual_check_out")
    out.mkdir(parents=True, exist_ok=True)
    set_default_surface_format()
    app = QApplication([])
    modelinfo.LogHub.get()
    prefs = QSettings(str(out / "prefs.ini"), QSettings.Format.IniFormat)
    prefs.clear()
    w = MainWindow(prefs)
    w.resize(1300, 820)
    w.show()
    vp, ctl = w.viewport, w.ctl
    errors: list[str] = []
    ctl.error.disconnect()  # record errors instead of opening dialogs
    ctl.error.connect(lambda title, msg: errors.append(f"{title}: {msg}"))
    subst = make_images(out)
    report: dict[str, dict] = {}

    def sub(v):
        if isinstance(v, str) and v in subst:
            return Text(subst[v])
        return v

    def frame():
        for _ in range(4):
            app.processEvents()
        vp.grabFramebuffer()
        for _ in range(2):
            app.processEvents()
        return vp.grabFramebuffer()

    def diff(a: QImage, b: QImage) -> float:
        if a.size() != b.size():
            return 1.0
        ba, bb = bytes(a.constBits()), bytes(b.constBits())
        step = 4 * 5
        n = sum(1 for i in range(0, len(ba), step) if ba[i:i + 3] != bb[i:i + 3])
        return n / (len(ba) // step)

    def prepare(model: Path, camera: str | None):
        ctl.cli.clear()
        w.open_files([str(model)])
        frame()

        def op():
            cam = vp.engine.window.camera
            cam.reset_to_bounds()
            cam.azimuth(30)
            cam.elevation(-40 if camera == "below" else 35)
            cam.set_current_as_default()
        vp.run(op)
        frame()

    def check(s):
        model, companions, value, camera = CASES.get(s.key, (WAVY, {}, None, None))
        if eng.missing_module(s.key):
            return {"result": "not in build", "why": f"no {eng.missing_module(s.key)} module"}
        if s.key in NEEDS_OTHER_DATA:
            return {"result": "needs other test data", "why": NEEDS_OTHER_DATA[s.key]}
        if s.key in NO_STILL_PICTURE and s.key not in CASES:
            return {"result": "no still-picture effect", "why": NO_STILL_PICTURE[s.key]}
        if value is None:
            sys.path.insert(0, str(ROOT / "tests"))
            from test_controller import _non_default
            value = _non_default(s, vp.engine.options)
        if value == "@FONT" and not subst["@FONT"]:
            return {"result": "skipped", "why": "no test font found"}
        prepare(model, camera)
        for k, v in companions.items():
            ctl.apply(k, sub(v))
        before = frame()
        errors.clear()
        ok = ctl.apply(s.key, sub(value))
        after = frame()
        d = diff(before, after)
        res = {"model": model.name, "with": {k: str(v) for k, v in companions.items()},
               "value": str(sub(value)), "changed": round(d, 4)}
        if not ok:
            res["result"] = "apply failed"
            res["why"] = "; ".join(errors)
        elif d > 0:
            res["result"] = "changes view"
        elif s.key in NO_STILL_PICTURE:
            res["result"] = "no still-picture effect"
            res["why"] = NO_STILL_PICTURE[s.key]
        else:
            res["result"] = "NO CHANGE"
            before.save(str(out / f"fail_{s.key}_before.png"))
            after.save(str(out / f"fail_{s.key}_after.png"))
        ctl.reset(s.key)
        for k in companions:
            ctl.reset(k)
        return res

    def run():
        try:
            only = set(sys.argv[2:])
            for s in catalogue.settings():
                if s.libf3d and (not only or s.key in only):
                    report[s.key] = check(s)
                    print(f"{report[s.key]['result']:24} {s.key}", flush=True)
        finally:
            (out / "visual_check.json").write_text(json.dumps(report, indent=1))
            app.quit()

    QTimer.singleShot(1500, run)
    app.exec()
    counts: dict[str, int] = {}
    for r in report.values():
        counts[r["result"]] = counts.get(r["result"], 0) + 1
    print(json.dumps(counts))
    return 0 if not counts.get("NO CHANGE") and not counts.get("apply failed") else 1


if __name__ == "__main__":
    sys.exit(main())
