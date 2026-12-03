# SPDX-License-Identifier: GPL-3.0-or-later
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))


@pytest.fixture(scope="session")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from threedopenview.viewport import set_default_surface_format
    set_default_surface_format()
    app = QApplication.instance() or QApplication([])
    yield app


class FakeViewport:
    """Stands in for F3DViewport with a real offscreen f3d engine and no OpenGL widget,
    so the controller can be tested headless. run() executes immediately."""

    def __init__(self):
        self.rendered = False
        import f3d
        from PySide6.QtCore import QObject, Signal

        class _Sig(QObject):
            fileLoaded = Signal(str)
            interacted = Signal()
            engineReady = Signal()
            infoReady = Signal(object)

        self._sig = _Sig()
        self.fileLoaded = self._sig.fileLoaded
        self.interacted = self._sig.interacted
        self.engineReady = self._sig.engineReady
        self.infoReady = self._sig.infoReady
        self.engine = f3d.Engine.create(True)
        self.engine.window.size = (320, 240)
        from threedopenview import engine as eng
        for name, value in eng.APP_DEFAULTS.items():
            self.engine.options[name] = value
        self.engine.options["scene.up_direction"] = "+Z"
        self.current_files, self.current_file, self._pending, self.info = [], None, None, None
        self.up = "+Z"
        self.reloads = 0
        self.managed_filename_info = ""
        self.fps = None

    def run(self, op):
        op()

    def update(self):
        pass

    def set_up(self, up):
        self.up = up
        if self.current_files:   # like F3DViewport: reload with F3D's camera for this up
            self.load(self.current_files, up)
        else:
            self.engine.options["scene.up_direction"] = up

    def reset_camera(self):
        self.engine.window.camera.reset_to_bounds()

    def after_render(self, op):
        self.engine.window.render()
        self.rendered = True
        op()

    def reload(self, keep_camera=True):
        self.reloads += 1
        self.kept_camera = keep_camera
        if self.current_files:
            self.load(self.current_files, self.up, keep_camera=keep_camera)

    def set_frame_rate(self, fps):
        self.fps = fps

    def load(self, paths, up=None, keep_camera=False):
        from threedopenview import engine as eng, modelinfo
        files = [str(p) for p in ([paths] if isinstance(paths, str) else paths)]
        self.up = up or eng.default_up(files[0])
        self.engine.options["scene.up_direction"] = self.up
        o = self.engine.options
        old, self.managed_filename_info = self.managed_filename_info, eng.filename_info(files)
        if o["ui.filename_info"] in ("", old):
            o["ui.filename_info"] = self.managed_filename_info
        hub = modelinfo.LogHub.get()
        hub.start_recording()
        cam = self.engine.window.camera
        had_model = self.info is not None and self.info.actors > 0
        saved = cam.state if keep_camera and had_model else None
        self.engine.scene.clear()
        self.engine.scene.add(files if len(files) > 1 else files[0])
        if saved is not None:
            cam.state = saved
        else:
            cam.reset_to_bounds()
        lines = hub.stop_recording()
        self.current_files, self.current_file = files, files[0]
        self.info = modelinfo.collect(self.engine, files, lines)
        self.fileLoaded.emit(files[0])

    def render(self):
        self.engine.window.render()
        self.rendered = True
        return self.engine.window.render_to_image()


@pytest.fixture
def fake_vp(qapp):
    return FakeViewport()


@pytest.fixture
def ctl(fake_vp):
    from threedopenview.controller import Controller
    return Controller(fake_vp)


@pytest.fixture
def win(qapp, tmp_path):
    from PySide6.QtCore import QSettings

    from threedopenview.app import MainWindow
    prefs = QSettings(str(tmp_path / "prefs.ini"), QSettings.Format.IniFormat)
    w = MainWindow(prefs)
    yield w
    w.close()
    w.deleteLater()
