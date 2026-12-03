# SPDX-License-Identifier: GPL-3.0-or-later
# 3dOpenView — M0 spike: the F3D engine rendering inside a PySide6 window.
#
# Run:   .venv/bin/python spike/m0_viewport.py [model-file]
# Check: .venv/bin/python spike/m0_viewport.py --self-check OUTDIR [model-file]
#        (renders, grabs frames before/after a synthetic orbit drag, writes PNGs
#         and a report, exits 0 on pass, 1 on fail)
from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path

import f3d
from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QImage, QOpenGLContext, QSurfaceFormat
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel, QMainWindow,
                               QVBoxLayout, QWidget)

I = f3d.Interactor

_BUTTONS = {
    Qt.MouseButton.LeftButton: I.MouseButton.LEFT,
    Qt.MouseButton.RightButton: I.MouseButton.RIGHT,
    Qt.MouseButton.MiddleButton: I.MouseButton.MIDDLE,
}

# Qt key -> F3D/VTK keysym for the non-printing keys F3D binds.
_KEYSYMS = {
    Qt.Key.Key_Escape: "Escape", Qt.Key.Key_Return: "Return", Qt.Key.Key_Enter: "Return",
    Qt.Key.Key_Space: "Space", Qt.Key.Key_Tab: "Tab", Qt.Key.Key_Backspace: "BackSpace",
    Qt.Key.Key_Delete: "Delete", Qt.Key.Key_Left: "Left", Qt.Key.Key_Right: "Right",
    Qt.Key.Key_Up: "Up", Qt.Key.Key_Down: "Down", Qt.Key.Key_Home: "Home",
    Qt.Key.Key_End: "End", Qt.Key.Key_PageUp: "Prior", Qt.Key.Key_PageDown: "Next",
    Qt.Key.Key_F1: "F1", Qt.Key.Key_F11: "F11", Qt.Key.Key_F12: "F12",
}


# Which way is "up" when a file is opened. F3D's own default is +Y (the glTF / games
# convention), but engineering formats and CAD tools are Z-up, and a CAD part shown Y-up
# lies on its side. Formats whose specification or usual exporters say Y-up keep +Y;
# everything else opens Z-up. The user can always change it (Up selector).
Y_UP_EXTENSIONS = {".gltf", ".glb", ".usd", ".usda", ".usdc", ".usdz", ".fbx", ".vrm",
                   ".wrl", ".vrml", ".x3d", ".dae", ".obj"}


def default_up(path: str | None) -> str:
    return "+Y" if path and Path(path).suffix.lower() in Y_UP_EXTENSIONS else "+Z"


def _proc_address(name) -> int:
    """get_proc_address callback for libf3d: resolve GL symbols via Qt's current context."""
    ctx = QOpenGLContext.currentContext()
    if isinstance(name, str):
        name = name.encode()
    addr = ctx.getProcAddress(name)
    return int(addr) if addr else 0


class F3DViewport(QOpenGLWidget):
    """A Qt widget that owns an f3d.Engine rendering into the widget's framebuffer."""

    def __init__(self, model: str | None, parent=None):
        super().__init__(parent)
        self.engine: f3d.Engine | None = None
        self._model = model
        self.up = default_up(model)
        self._last = time.monotonic()
        self.init_error: str | None = None
        self.gl_info: dict = {}
        # Give the widget's framebuffer no alpha channel. VTK leaves background alpha at 0;
        # with an alpha channel (Wayland EGL, Windows drivers) Qt then composites the
        # viewport as transparent: black background, washed-out grid. Without one, alpha
        # always reads as opaque and we never have to touch VTK's GL state.
        GL_RGB8 = 0x8051
        self.setTextureFormat(GL_RGB8)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        # F3D's event loop drives animation and smooth camera moves: tick it ~60 Hz.
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    # --- GL lifecycle -----------------------------------------------------
    def initializeGL(self):
        try:
            ctx = self.context()
            fmt = ctx.format()
            self.gl_info = {
                "qt_platform": QGuiApplication.platformName(),
                "gl_version": f"{fmt.majorVersion()}.{fmt.minorVersion()}",
                "profile": str(fmt.profile()).split(".")[-1],
                "gles": ctx.isOpenGLES(),
            }
            f = ctx.functions()
            self.gl_info["renderer"] = f.glGetString(0x1F01)  # GL_RENDERER
            self.gl_info["vendor"] = f.glGetString(0x1F00)  # GL_VENDOR
            self.engine = f3d.Engine.create_external(_proc_address)
            o = self.engine.options
            o["ui.axis"] = True
            o["render.grid.enable"] = True
            o["render.effect.antialiasing.mode"] = "fxaa"
            o["ui.filename"] = True
            o["scene.up_direction"] = self.up  # must be set before loading for the first view
            if self._model:
                self.engine.scene.add(self._model)
            self._timer.start(16)
        except Exception as exc:  # report, don't crash (SPEC 4: graphics fallback)
            self.init_error = f"{type(exc).__name__}: {exc}"
            self.engine = None

    def set_up(self, up: str):
        """Change the up direction live; libf3d re-orients the loaded model immediately."""
        self.up = up
        if self.engine:
            self.engine.options["scene.up_direction"] = up
            self.engine.window.camera.reset_to_bounds()
            self.update()

    def resizeGL(self, w, h):
        if self.engine:
            r = self.devicePixelRatioF()
            self.engine.window.size = (int(w * r), int(h * r))

    def paintGL(self):
        if self.engine:
            self._refresh_camera()
            self.engine.window.render()

    def _refresh_camera(self):
        """Work around a libf3d/VTK quirk (seen in f3d 3.4.1 … 4.0.1): a purely horizontal
        orbit moves the camera position without recomputing VTK's cached view transform, so
        the geometry is drawn from the old viewpoint while the headlight follows the new
        one. A real SetPosition (nudge and restore) forces the recompute."""
        c = self.engine.window.camera
        pos = c.position
        if pos != getattr(self, "_last_cam_pos", None):
            x, y, z = pos
            c.position = (x + 1e-6, y, z)
            c.position = (x, y, z)
            self._last_cam_pos = pos

    def _tick(self):
        if not self.engine:
            return
        now = time.monotonic()
        self.engine.interactor.trigger_event_loop(now - self._last)
        self._last = now
        self.update()

    # --- input forwarding -------------------------------------------------
    def _pos(self, p: QPointF):
        r = self.devicePixelRatioF()
        self.engine.interactor.trigger_mouse_position(p.x() * r, p.y() * r)

    def _mods(self, m):
        ctrl = bool(m & Qt.KeyboardModifier.ControlModifier)
        shift = bool(m & Qt.KeyboardModifier.ShiftModifier)
        mod = (I.InputModifier.CTRL_SHIFT if ctrl and shift else I.InputModifier.CTRL if ctrl
               else I.InputModifier.SHIFT if shift else I.InputModifier.NONE)
        self.engine.interactor.trigger_mod_update(mod)

    def mouseMoveEvent(self, e):
        if self.engine:
            self._mods(e.modifiers())
            self._pos(e.position())
            self.update()

    def _button(self, e, action):
        if self.engine and e.button() in _BUTTONS:
            self._mods(e.modifiers())
            self._pos(e.position())
            self.engine.interactor.trigger_mouse_button(action, _BUTTONS[e.button()])
            self.update()

    def mousePressEvent(self, e):
        self._button(e, I.InputAction.PRESS)

    def mouseReleaseEvent(self, e):
        self._button(e, I.InputAction.RELEASE)

    def wheelEvent(self, e):
        if self.engine:
            d = e.angleDelta().y()
            if d:
                self.engine.interactor.trigger_mouse_wheel(
                    I.WheelDirection.FORWARD if d > 0 else I.WheelDirection.BACKWARD)
                self.update()

    def _key(self, e, action):
        if not self.engine or e.isAutoRepeat():
            return
        self._mods(e.modifiers())
        sym = _KEYSYMS.get(e.key())
        if sym is None and e.text() and e.text().isprintable():
            sym = e.text().upper() if e.text().isalpha() else e.text()
        if sym:
            self.engine.interactor.trigger_keyboard_key(action, sym)
        if action == I.InputAction.PRESS and e.text() and e.text().isprintable():
            self.engine.interactor.trigger_text_character(ord(e.text()[0]))
        self.update()

    def keyPressEvent(self, e):
        self._key(e, I.InputAction.PRESS)

    def keyReleaseEvent(self, e):
        self._key(e, I.InputAction.RELEASE)


def _set_default_format():
    fmt = QSurfaceFormat()
    fmt.setRenderableType(QSurfaceFormat.RenderableType.OpenGL)
    fmt.setVersion(3, 2)
    fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    fmt.setDepthBufferSize(24)
    fmt.setStencilBufferSize(8)
    # No alpha buffer: VTK leaves background alpha at 0 and Qt then composites the
    # viewport as transparent (black background, washed-out grid).
    QSurfaceFormat.setDefaultFormat(fmt)


def _diff(a: QImage, b: QImage) -> float:
    """Fraction of sampled pixels that differ between two grabs."""
    if a.size() != b.size():
        return 1.0
    w, h, n, changed = a.width(), a.height(), 0, 0
    for y in range(0, h, 4):
        for x in range(0, w, 4):
            n += 1
            if a.pixel(x, y) != b.pixel(x, y):
                changed += 1
    return changed / max(n, 1)


def _silhouette_diff(a: QImage, b: QImage) -> float:
    """Fraction of sampled pixels in the top 60 % (above the grid) where one image shows
    model and the other shows background. Robust to shading-only changes."""
    if a.size() != b.size():
        return 1.0
    bga, bgb = a.pixel(1, 1), b.pixel(1, 1)
    n = c = 0
    for y in range(0, int(a.height() * 0.6), 4):
        for x in range(0, a.width(), 4):
            n += 1
            c += (a.pixel(x, y) != bga) != (b.pixel(x, y) != bgb)
    return c / max(n, 1)


def _nonbackground(img: QImage) -> float:
    """Fraction of sampled pixels that differ from the top-left corner colour."""
    bg = img.pixel(1, 1)
    w, h, n, c = img.width(), img.height(), 0, 0
    for y in range(0, h, 4):
        for x in range(0, w, 4):
            n += 1
            c += img.pixel(x, y) != bg
    return c / max(n, 1)


def self_check(app: QApplication, win: QMainWindow, vp: F3DViewport, outdir: Path) -> int:
    outdir.mkdir(parents=True, exist_ok=True)
    report = {"python": sys.version.split()[0], "os": platform.platform(),
              "f3d": f3d.__version__, "qt": __import__("PySide6").__version__}
    result = {"rc": 1}

    def step1():
        report.update(vp.gl_info)
        if vp.init_error or not vp.engine:
            report["error"] = vp.init_error or "engine not created"
            return finish()
        before = vp.grabFramebuffer()
        before.save(str(outdir / "before.png"))
        report["model_coverage"] = round(_nonbackground(before), 3)
        bg = before.pixelColor(2, 2)
        report["background_rgba"] = [bg.red(), bg.green(), bg.blue(), bg.alpha()]
        report["cam_start"] = cam()
        # Synthetic orbit: left-drag 200 px to the right through real Qt events.
        c = QPointF(vp.width() / 2, vp.height() / 2)
        from PySide6.QtGui import QMouseEvent
        from PySide6.QtCore import QEvent
        L, NB = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
        app.sendEvent(vp, QMouseEvent(QEvent.Type.MouseMove, c, c, Qt.MouseButton.NoButton,
                                      Qt.MouseButton.NoButton, NB))
        app.sendEvent(vp, QMouseEvent(QEvent.Type.MouseButtonPress, c, c, L, L, NB))
        for i in range(1, 21):
            p = QPointF(c.x() + i * 10, c.y())
            app.sendEvent(vp, QMouseEvent(QEvent.Type.MouseMove, p, p, Qt.MouseButton.NoButton, L, NB))
            vp.engine.interactor.trigger_event_loop(0.016)
        app.sendEvent(vp, QMouseEvent(QEvent.Type.MouseButtonRelease, p, p, L, Qt.MouseButton.NoButton, NB))
        QTimer.singleShot(400, lambda: step2(before))

    def step2(before):
        report["cam_after_qt_drag"] = cam()
        after = vp.grabFramebuffer()
        after.save(str(outdir / "after_orbit.png"))
        report["orbit_silhouette_change"] = round(_silhouette_diff(before, after), 3)
        # Wheel zoom and a key press (F3D's "E" toggles edges), both as real Qt events.
        from PySide6.QtGui import QKeyEvent, QWheelEvent
        from PySide6.QtCore import QEvent, QPoint
        c = QPointF(vp.width() / 2, vp.height() / 2)
        app.sendEvent(vp, QWheelEvent(c, c, QPoint(0, 0), QPoint(0, 120), Qt.MouseButton.NoButton,
                                      Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False))
        vp.engine.interactor.trigger_event_loop(0.016)
        report["cam_after_wheel"] = cam()
        o = vp.engine.options
        edges = lambda: o["render.show_edges"] if o.has_value("render.show_edges") else False
        e0 = edges()
        for t in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            app.sendEvent(vp, QKeyEvent(t, Qt.Key.Key_E, Qt.KeyboardModifier.NoModifier, "e"))
        vp.engine.interactor.trigger_event_loop(0.016)
        report["edges_before_after_E"] = [e0, edges()]
        QTimer.singleShot(300, step3)

    def step3():
        vp.grabFramebuffer().save(str(outdir / "after_all.png"))
        moved = lambda a, b: max(abs(p - q) for p, q in zip(report[a], report[b])) > 1e-3
        checks = {
            "model_visible": report["model_coverage"] > 0.02,
            # F3D default background is 0.2 grey = 51; must also be opaque.
            "background_is_opaque_f3d_grey": report["background_rgba"] == [51, 51, 51, 255],
            "qt_drag_orbits_camera": moved("cam_start", "cam_after_qt_drag"),
            "qt_drag_changes_picture": report["orbit_silhouette_change"] > 0.02,
            "qt_wheel_zooms": moved("cam_after_qt_drag", "cam_after_wheel"),
            "qt_key_E_toggles_edges": report["edges_before_after_E"][0] != report["edges_before_after_E"][1],
        }
        report["checks"] = checks
        report["pass"] = all(checks.values())
        result["rc"] = 0 if report["pass"] else 1
        finish()

    def cam():
        return [round(v, 4) for v in vp.engine.window.camera.position]

    def finish():
        (outdir / "report.json").write_text(json.dumps(report, indent=2))
        print(json.dumps(report, indent=2))
        app.exit(result["rc"])

    QTimer.singleShot(1500, step1)
    return app.exec()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="3dOpenView M0 viewport spike")
    ap.add_argument("model", nargs="?")
    ap.add_argument("--self-check", metavar="OUTDIR", type=Path)
    args = ap.parse_args(argv)

    _set_default_format()
    app = QApplication(sys.argv[:1])
    win = QMainWindow()
    win.setWindowTitle("3dOpenView — M0 spike")
    central = QWidget()
    lay = QVBoxLayout(central)
    lay.setContentsMargins(0, 0, 0, 0)
    vp = F3DViewport(args.model)
    lay.addWidget(vp, 1)
    bar = QHBoxLayout()
    bar.setContentsMargins(6, 2, 6, 2)
    bar.addWidget(QLabel("Up:"))
    up_box = QComboBox()
    for label, value in (("Z up (CAD, 3D printing)", "+Z"), ("Y up (glTF, games)", "+Y"),
                         ("X up", "+X"), ("−Z up", "-Z"), ("−Y up", "-Y"), ("−X up", "-X")):
        up_box.addItem(label, value)
    up_box.setCurrentIndex(up_box.findData(vp.up))
    bar.addWidget(up_box)
    cmd = QLabel()
    cmd.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    bar.addWidget(cmd, 1)
    bar.addWidget(QLabel(f"F3D {f3d.__version__}  ·  {QGuiApplication.platformName()}"))
    lay.addLayout(bar)

    def show_cmd():
        model = f" {args.model}" if args.model else ""
        cmd.setText(f"  Equivalent:  <code>f3d --up={vp.up}{model}</code>")

    def on_up(i):
        vp.set_up(up_box.itemData(i))
        show_cmd()
        vp.setFocus()

    up_box.currentIndexChanged.connect(on_up)
    show_cmd()
    win.setCentralWidget(central)
    win.resize(1000, 700)
    win.show()

    if args.self_check:
        return self_check(app, win, vp, args.self_check)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
