# SPDX-License-Identifier: GPL-3.0-or-later
"""F3D's renderer inside a Qt widget (proven in M0, spike/M0_RESULTS.md)."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import f3d
from PySide6.QtCore import QPointF, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication, QOpenGLContext, QSurfaceFormat
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from . import engine as eng
from . import modelinfo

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

GL_RGB8 = 0x8051


def set_default_surface_format() -> None:
    """Call before QApplication is created."""
    fmt = QSurfaceFormat()
    fmt.setRenderableType(QSurfaceFormat.RenderableType.OpenGL)
    fmt.setVersion(3, 2)
    fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    fmt.setDepthBufferSize(24)
    fmt.setStencilBufferSize(8)
    QSurfaceFormat.setDefaultFormat(fmt)


def _proc_address(name) -> int:
    """get_proc_address callback for libf3d: resolve GL symbols via Qt's current context."""
    ctx = QOpenGLContext.currentContext()
    if isinstance(name, str):
        name = name.encode()
    addr = ctx.getProcAddress(name)
    return int(addr) if addr else 0


class F3DViewport(QOpenGLWidget):
    """A widget that owns an f3d.Engine rendering into the widget's framebuffer."""

    engineReady = Signal()
    engineFailed = Signal(str)
    fileLoaded = Signal(str)        # first file of the group
    loadFailed = Signal(str, str)   # path, message
    infoReady = Signal(object)      # modelinfo.ModelInfo after each load
    interacted = Signal()           # a key/mouse action may have changed options

    def __init__(self, parent=None):
        super().__init__(parent)
        self.engine: f3d.Engine | None = None  # keep the reference (M0 lesson)
        self.init_error: str | None = None
        self.gl_info: dict = {}
        self.current_file: str | None = None
        self.current_files: list[str] = []
        self.managed_filename_info = ""   # what we put in ui.filename_info on load
        self.info: modelinfo.ModelInfo | None = None
        self.up = "+Z"
        self._pending: str | None = None
        self._last = time.monotonic()
        self._last_cam_pos = None
        self._ops: list = []  # engine work deferred to paintGL (see _defer)
        self._post: list = []
        self._quiet_start = False
        self._tick_failed = False
        self.rendered = False  # True once F3D has drawn a frame (binding docs need it)  # engine work to run after the next rendered frame
        # No alpha channel in the widget framebuffer: VTK leaves background alpha at 0,
        # which Qt would otherwise composite as transparent (M0 problem 2).
        self.setTextureFormat(GL_RGB8)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    # --- public API --------------------------------------------------------------------
    def _defer(self, op) -> None:
        """Run `op()` at the start of the next paintGL.

        libf3d may render while loading or resetting, and VTK must only touch OpenGL
        while Qt has the widget's context current *and* its framebuffer bound — i.e.
        inside paintGL. Calling the engine from outside (even after makeCurrent()) left
        VTK with a stale framebuffer and later crashed the event loop (M1 finding)."""
        self._ops.append(op)
        self.update()

    @staticmethod
    def _emit_later(signal, *args) -> None:
        """Deliver a signal after the current GL callback returns. Handlers may open
        dialogs; a modal dialog's event loop running inside paintGL/initializeGL would
        re-enter F3D mid-frame and corrupt VTK's cached state (SPEC 5.5)."""
        QTimer.singleShot(0, lambda: signal.emit(*args))

    def run(self, op) -> None:
        """Public form of _defer for callers that must touch the engine (camera …)."""
        if self.engine:
            self._defer(op)

    def load(self, paths, up: str | None = None, keep_camera: bool = False) -> None:
        """Open one model file or a group of files shown together. Before the GL context
        exists the request is queued. `up=None` picks the default for the first file."""
        files = [str(p) for p in ([paths] if isinstance(paths, (str, Path)) else paths)]
        if not files:
            return
        self.up = up or eng.default_up(files[0])
        self._pending = files
        if not self.engine:
            return
        up_now = self.up
        hub = modelinfo.LogHub.get()

        def op():
            self._pending = None
            hub.start_recording()
            try:
                cam = self.engine.window.camera
                # never carry over a camera from an empty scene (nothing loaded or a load
                # that produced no geometry): libf3d's camera then is not the user's view
                had_model = self.info is not None and self.info.actors > 0
                saved = cam.state if keep_camera and had_model else None
                o = self.engine.options
                o["scene.up_direction"] = up_now
                old, self.managed_filename_info = self.managed_filename_info, eng.filename_info(files)
                if o["ui.filename_info"] in ("", old):
                    o["ui.filename_info"] = self.managed_filename_info
                self.engine.scene.clear()
                self.engine.scene.add(files if len(files) > 1 else files[0])
                if saved is not None:
                    cam.state = saved
                else:
                    cam.reset_to_bounds()
            except Exception as exc:
                hub.stop_recording()
                self._emit_later(self.loadFailed, files[0], f"{type(exc).__name__}: {exc}")
                return
            lines = hub.stop_recording()
            self.current_files = files
            self.current_file = files[0]
            self.info = modelinfo.collect(self.engine, files, lines)
            info = self.info
            self._emit_later(self.fileLoaded, files[0])
            self._emit_later(self.infoReady, info)
        self._defer(op)

    def after_render(self, op) -> None:
        """Run op after the next frame has been rendered (for options libf3d only lets
        go of once the opposite value has been drawn)."""
        if self.engine:
            self._post.append(op)
            self.update()

    def reload(self, keep_camera: bool = True) -> None:
        """Load the current files again — needed after options marked 'on load', and to
        restore the model's own values after an optional option is unset (libf3d keeps
        the last value on the actor). The camera stays where the user put it."""
        if self.current_files:
            self.load(self.current_files, self.up, keep_camera=keep_camera)

    def set_frame_rate(self, fps: float) -> None:
        self._timer.setInterval(max(1, int(1000 / max(fps, 1.0))))

    def set_up(self, up: str) -> None:
        """Change the up direction live. The model is loaded again with the new up so the
        view is exactly what `f3d --up=… file` shows: reset_to_bounds() alone would keep
        the old view direction and view-up."""
        self.up = up
        if self.current_files:
            self.load(self.current_files, up)
        elif self.engine:
            self._defer(lambda: self.engine.options.__setitem__("scene.up_direction", up))

    def reset_camera(self) -> None:
        if self.engine:
            self._defer(lambda: self.engine.window.camera.reset_to_bounds())

    # --- GL lifecycle --------------------------------------------------------------------
    def initializeGL(self):
        try:
            if msg := eng.check_version():
                raise RuntimeError(msg)
            ctx = self.context()
            fmt = ctx.format()
            f = ctx.functions()
            self.gl_info = {
                "qt_platform": QGuiApplication.platformName(),
                "gl_version": f"{fmt.majorVersion()}.{fmt.minorVersion()}",
                "renderer": f.glGetString(0x1F01),
                "vendor": f.glGetString(0x1F00),
            }
            # VTK's first frames in an external context query default-framebuffer colour
            # sizes, which a core profile refuses (GL_INVALID_ENUM): harmless warnings that
            # would light F3D's console badge on every start. Quiet until the first frame.
            f3d.Log.set_verbose_level(f3d.Log.QUIET)
            self._quiet_start = True
            self.engine = eng.create_external(_proc_address)
            o = self.engine.options
            for name, value in eng.APP_DEFAULTS.items():
                o[name] = value
            o["scene.up_direction"] = self.up
            self._timer.start(16)
            self._emit_later(self.engineReady)
        except Exception as exc:  # SPEC 4: report clearly, do not crash
            self.init_error = f"{type(exc).__name__}: {exc}"
            self.engine = None
            self._emit_later(self.engineFailed, self.init_error)
            return
        if self._pending:
            self.load(self._pending, self.up)

    def resizeGL(self, w, h):
        if self.engine:
            r = self.devicePixelRatioF()
            self.engine.window.size = (int(w * r), int(h * r))

    def paintGL(self):
        if self.engine:
            ops, self._ops = self._ops, []
            for op in ops:
                op()
            self._refresh_camera()
            self.engine.window.render()
            self.rendered = True
            if self._quiet_start:
                self._quiet_start = False
                f3d.Log.set_verbose_level(f3d.Log.DEBUG)
            post, self._post = self._post, []
            for op in post:
                op()
            if post:
                self.update()

    def _refresh_camera(self):
        """libf3d 3.4.1-4.0.1: a purely horizontal orbit moves the camera without
        recomputing VTK's cached view transform (M0 problem 1). A real SetPosition
        (nudge and restore) forces the recompute."""
        c = self.engine.window.camera
        pos = c.position
        if pos != self._last_cam_pos:
            x, y, z = pos
            c.position = (x + 1e-6, y, z)
            c.position = (x, y, z)
            self._last_cam_pos = pos

    def _tick(self):
        if not self.engine:
            return
        now = time.monotonic()
        try:
            self.engine.interactor.trigger_event_loop(now - self._last)
        except Exception as exc:  # report once in the F3D log pane, keep running
            if not self._tick_failed:
                self._tick_failed = True
                msg = (f"3dOpenView: F3D's event loop failed ({type(exc).__name__}: {exc}). "
                       "If the view looks wrong, reopen the file (F5).")
                print(msg, file=sys.stderr)
                modelinfo.LogHub.get().line.emit("ERROR", msg)
        self._last = now
        self.update()

    # --- input forwarding --------------------------------------------------------------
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
        self.interacted.emit()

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
        self.interacted.emit()
