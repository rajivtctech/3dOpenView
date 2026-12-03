"""Make the User Guide's screenshots and example pictures from the real program.

    QT_QPA_PLATFORM=offscreen .venv/bin/python docs/tools/make_screenshots.py

Runs fully offscreen on Linux (Qt's offscreen platform gets OpenGL from Mesa), with its
own temporary settings, so nothing appears on screen and the user's settings are left
alone. Pictures go to docs/user-guide/images/. Needs Pillow (dev tool) for the montages.
"""
from __future__ import annotations

import math
import os
import shutil
import struct
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_SCALE_FACTOR", "1.5")      # crisp pictures in print
IMG = ROOT / "docs" / "user-guide" / "images"
MODELS = ROOT / "docs" / "user-guide" / "models"
DATA = ROOT / "tests" / "data"


# --- a demonstration part ---------------------------------------------------------------------

def _box(x0, y0, z0, x1, y1, z1):
    p = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return [t for a, b, c, d in q for t in ((p[a], p[b], p[c]), (p[a], p[c], p[d]))]


def _cylinder(cx, cy, z0, z1, r, n=48):
    tris = []
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p0 = (cx + r * math.cos(a), cy + r * math.sin(a))
        p1 = (cx + r * math.cos(b), cy + r * math.sin(b))
        tris += [((*p0, z0), (*p1, z0), (*p1, z1)), ((*p0, z0), (*p1, z1), (*p0, z1)),
                 ((cx, cy, z1), (*p0, z1), (*p1, z1)), ((cx, cy, z0), (*p1, z0), (*p0, z0))]
    return tris


def _wedge(x0, x1, y0, y1, z0, h):
    """A triangular gusset: right angle at (y0, z0), along X."""
    a, b, c = (y0, z0), (y1, z0), (y0, z0 + h)
    tris = []
    for (p, q) in ((a, b), (b, c), (c, a)):
        tris += [((x0, *p), (x1, *p), (x1, *q)), ((x0, *p), (x1, *q), (x0, *q))]
    tris += [((x0, *a), (x0, *c), (x0, *b)), ((x1, *a), (x1, *b), (x1, *c))]
    return tris


def write_bracket(path: Path) -> Path:
    """An angle bracket with gussets and bosses, Z up, millimetres (binary STL)."""
    tris = _box(0, 0, 0, 120, 80, 8) + _box(0, 0, 8, 120, 10, 90)
    tris += _wedge(14, 22, 10, 60, 8, 50) + _wedge(98, 106, 10, 60, 8, 50)
    for x in (30, 90):
        tris += _cylinder(x, 55, 8, 16, 11)
    for x in (30, 90):           # bosses on the upright's face (axis along Y, at z = 66)
        for t in _cylinder(x, 66, 10, 18, 9):
            tris.append(tuple((p[0], p[2], p[1]) for p in t[::-1]))
    # mirror in Y so the gussets and bosses face F3D's front camera (which looks along +Y)
    tris = [tuple((x, 80 - y, z) for (x, y, z) in t[::-1]) for t in tris]
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(b"3dOpenView demonstration bracket".ljust(80, b" "))
        fh.write(struct.pack("<I", len(tris)))
        for t in tris:
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
            ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
            n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
            ln = math.sqrt(sum(c * c for c in n)) or 1.0
            fh.write(struct.pack("<12fH", *(c / ln for c in n), *t[0], *t[1], *t[2], 0))
    return path


# --- driving the program -----------------------------------------------------------------------

class Shots:
    def __init__(self):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication

        from threedopenview import app as appmod
        from threedopenview import modelinfo
        appmod.set_default_surface_format()
        self.qapp = QApplication.instance() or QApplication([])
        self.qapp.setOrganizationName("3dOpenView-docs")
        self.qapp.setApplicationName("3dOpenView")
        self.tmp = Path(tempfile.mkdtemp(prefix="3dov-shots-"))
        modelinfo.LogHub.get()
        self.prefs = QSettings(str(self.tmp / "prefs.ini"), QSettings.Format.IniFormat)
        self.win = appmod.MainWindow(self.prefs)
        self.win.resize(1400, 860)          # the program's first-start size and docks
        self.win.resizeDocks([self.win.dock, self.win.info_dock], [500, 300],
                             appmod.Qt.Orientation.Horizontal)
        self.win.show()
        self.pump(20)

    def pump(self, n=5, wait=0.0):
        end = time.monotonic() + wait
        for _ in range(n):
            self.qapp.processEvents()
            self.win.viewport.grabFramebuffer()
        while time.monotonic() < end:
            self.qapp.processEvents()
            time.sleep(0.02)

    def open(self, *paths, up=None):
        got = []
        self.win.viewport.fileLoaded.connect(got.append)
        self.win.open_files([str(p) for p in paths], up=up)
        end = time.monotonic() + 60
        while not got and time.monotonic() < end:
            self.pump(1)
            time.sleep(0.01)
        self.win.viewport.fileLoaded.disconnect(got.append)
        if not got:
            raise SystemExit(f"did not load {paths}")
        self.pump(10)

    def command(self, text):
        self.win.apply_command(text)
        self.pump(10, wait=0.5)

    def clean(self, text: str) -> str:
        for a, b in ((str(MODELS), "~/Models"), (str(DATA), "~/Models"),
                     (str(self.tmp / "batch"), "~/Pictures/3dOpenView"),
                     (str(self.tmp), "~/Documents"), (str(ROOT), "~/3dOpenView"),
                     (str(Path.home()), "~")):
            text = text.replace(a, b)
        return text

    def scrub(self, widget):
        """No local folder names in the pictures: every text in `widget` and the main
        window's bars shows paths as ~/…"""
        from PySide6.QtWidgets import (QComboBox, QLabel, QLineEdit, QListWidget,
                                       QPlainTextEdit, QTableWidget, QTextBrowser)
        c = self.clean
        for root in {widget, self.win}:
            for w in root.findChildren(QLineEdit):
                if c(w.text()) != w.text():
                    w.setText(c(w.text()))
                    w.setCursorPosition(0)
            for w in root.findChildren(QListWidget):
                for i in range(w.count()):
                    w.item(i).setText(c(w.item(i).text()))
            for w in root.findChildren(QTableWidget):
                for r in range(w.rowCount()):
                    for k in range(w.columnCount()):
                        it = w.item(r, k)
                        if it is not None:
                            it.setText(c(it.text()))
            for w in root.findChildren(QTextBrowser):
                h = w.toHtml()
                if c(h) != h:
                    w.setHtml(c(h))
            for w in root.findChildren(QPlainTextEdit):
                if c(w.toPlainText()) != w.toPlainText():
                    w.setPlainText(c(w.toPlainText()))
            for w in root.findChildren(QLabel):
                if c(w.text()) != w.text():
                    w.setText(c(w.text()))
            for w in root.findChildren(QComboBox):
                for i in range(w.count()):
                    w.setItemText(i, c(w.itemText(i)))
        msg = self.win.statusBar().currentMessage()
        if msg:
            self.win.statusBar().showMessage(c(msg))
        widget.setWindowTitle(c(widget.windowTitle()))

    def grab(self, widget, name, crop=None):
        self.pump(5)
        self.scrub(widget)
        for _ in range(3):
            self.qapp.processEvents()
        pm = widget.grab()
        vp = self.win.viewport
        # Qt's offscreen platform leaves the OpenGL area out of a window grab: paste it in
        if (widget is not vp and widget.isAncestorOf(vp) and vp.isVisible()
                and not self.win.welcome.isVisible() and vp.current_files):
            from PySide6.QtCore import QPoint, QRect
            from PySide6.QtGui import QImage, QPainter
            img = QImage(str(self.view_image()))
            p = QPainter(pm)
            p.drawImage(QRect(vp.mapTo(widget, QPoint(0, 0)), vp.size()), img)
            p.end()
        if crop is not None:
            pm = pm.copy(*crop)
        out = IMG / f"{name}.png"
        pm.save(str(out))
        print("  ", out.relative_to(ROOT), pm.width(), "×", pm.height())
        return out

    def view_image(self, out=None) -> Path:
        """The 3D view as F3D draws it, made by the render worker with the window's exact
        settings and camera (an offscreen window's own framebuffer cannot be read back
        reliably)."""
        from threedopenview import render
        vp = self.win.viewport
        r = vp.devicePixelRatioF()
        opts = render.engine_options(vp.engine)
        out = out or self.tmp / "view.png"
        job = render.make_job([{"files": list(vp.current_files), "out": str(out)}],
                              size=(round(vp.width() * r), round(vp.height() * r)),
                              options=opts, view="camera",
                              camera=render.camera_state(vp.engine.window.camera), up=vp.up,
                              filename_info=bool(opts.get("ui.filename")))
        return Path(self.render(job)[0])

    def grab_dialog(self, dlg, name, size=None):
        if size:
            dlg.resize(*size)
        dlg.show()
        for _ in range(10):
            self.qapp.processEvents()
        out = self.grab(dlg, name)
        dlg.hide()
        return out

    def render(self, job):
        from threedopenview.render_ui import RenderRunner
        r = RenderRunner()
        done = []
        r.finished.connect(done.append)
        r.start(job)
        end = time.monotonic() + 300
        while not done and time.monotonic() < end:
            self.qapp.processEvents()
            time.sleep(0.02)
        if not done or done[0]["errors"]:
            raise SystemExit(f"render failed: {done}")
        return done[0]["outputs"]

    def look_job(self, items, size=(900, 640), view="isometric", **kw):
        from threedopenview import render
        opts = render.engine_options(self.win.viewport.engine)
        return render.make_job(items, size=size, options=opts, view=view, out_dir=str(self.tmp),
                               up=self.win.viewport.up, **kw)


def montage(paths, out, cols, labels=None, pad=16):
    from PIL import Image, ImageDraw, ImageFont
    ims = [Image.open(p).convert("RGB") for p in paths]
    w, h = ims[0].size
    rows = math.ceil(len(ims) / cols)
    lab = 44 if labels else 0
    sheet = Image.new("RGB", (cols * w + (cols + 1) * pad, rows * (h + lab) + (rows + 1) * pad),
                      "white")
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 28)
    except OSError:
        font = ImageFont.load_default()
    d = ImageDraw.Draw(sheet)
    for i, im in enumerate(ims):
        x = pad + (i % cols) * (w + pad)
        y = pad + (i // cols) * (h + lab + pad)
        sheet.paste(im, (x, y))
        if labels:
            tw = d.textlength(labels[i], font=font)
            d.text((x + (w - tw) / 2, y + h + 8), labels[i], fill="#333", font=font)
    sheet.save(out, optimize=True)
    print("  ", Path(out).relative_to(ROOT), sheet.size)


def main() -> int:
    IMG.mkdir(parents=True, exist_ok=True)
    bracket = write_bracket(MODELS / "bracket.stl")
    s = Shots()
    win = s.win
    from threedopenview import catalogue, config
    from threedopenview.app import HelpDialog

    print("welcome")
    s.prefs.setValue("recent", [str(bracket), str(DATA / "wavy_arrays.vtk")])
    win.show_welcome(True)
    s.grab(win, "welcome")

    print("sample model")
    win.open_sample()
    s.pump(10, wait=1.5)
    win.set_level("standard")
    s.grab(win, "sample")

    print("bracket and panels")
    win.ctl.apply_values([], base="app")
    s.open(bracket, up="+Z")
    s.command("f3d --up=+Z --anti-aliasing=fxaa --axis --grid --edges")
    win.ctl.set_view("isometric")
    s.pump(10)
    s.grab(win, "main-window")
    s.grab(win.command_bar, "command-bar")
    win.set_level("basic")
    s.grab(win.dock, "panel-basic")
    for level, panels in (("standard", ("view", "look", "lighting", "coloring", "animation",
                                         "files")), ("expert", ("advanced",))):
        win.set_level(level)
        for i, p in enumerate(catalogue.PANELS):
            if p in panels:
                win.browser.nav.setCurrentRow(i)
                s.grab(win.dock, f"panel-{p}")
    win.set_level("standard")
    win.browser.nav.setCurrentRow(0)
    win.browser.search.setText("grid")
    s.grab(win.dock, "search")
    win.browser.search.clear()

    print("help, info, log")
    up = next(x for x in catalogue.settings() if x.key == "scene.up_direction")
    s.grab_dialog(HelpDialog(up, win), "help-dialog", (620, 560))
    win.info_dock.raise_()
    s.grab(win.info_dock, "model-info")
    win.log_pane.set_threshold("debug")
    win.log_pane.text.clear()   # drop offscreen-only GL noise from earlier steps
    win.viewport.reload()
    s.pump(20, wait=1.0)
    win.log_dock.raise_()
    s.grab(win.log_dock, "log")
    win.log_pane.set_threshold("info")
    win.info_dock.raise_()

    print("command bar, edited")
    win.command_bar.edit.setText("f3d --up=+Z --grid --color=#3a7bd5 --edges bracket.stl")
    win.command_bar._set_dirty(True)
    s.grab(win.command_bar, "command-bar-edited")
    win.command_bar.revert()

    print("dialogs")
    from threedopenview.config_ui import ConfigEditor, F3DConfigLocations
    from threedopenview.help_ui import ReportProblemDialog, ShortcutSheet
    from threedopenview.integration_ui import DefaultViewerDialog
    from threedopenview.render_ui import BatchDialog, SaveImageDialog
    s.grab_dialog(SaveImageDialog(win), "save-image", (640, 230))
    cfg = s.tmp / "f3d-settings.json"
    config.write(cfg, [config.Block(options={"grid": True, "axis": True,
                                              "anti-aliasing": "fxaa"}),
                       config.Block(options={"up": "+Y", "edges": False}, match=r"*.gl{tf,b}",
                                    match_type="glob"),
                       config.Block(options={"edges": True, "color": "#e0a030"},
                                    match=r".*\.stl")])
    ed = ConfigEditor(win, str(cfg))
    ed.block_list.setCurrentRow(2)
    s.grab_dialog(ed, "config-editor", (900, 520))
    ed.dirty = False
    s.grab_dialog(F3DConfigLocations(win), "config-locations", (760, 420))
    s.grab_dialog(DefaultViewerDialog(win), "default-viewer", (820, 640))
    s.grab_dialog(ShortcutSheet(win), "shortcuts", (760, 720))
    s.grab_dialog(ReportProblemDialog(win), "report-problem", (640, 360))

    print("batch render")
    b = BatchDialog(win)
    b.add_paths([str(bracket), str(DATA / "lblock.stl"), str(DATA / "wavy_arrays.vtk"),
                 str(DATA / "spiral_points.vtk"), str(DATA / "ball_volume.vtk")])
    b.out_dir.setText(str(s.tmp / "batch"))
    b.resize(760, 720)
    b.show()
    b.start()
    end = time.monotonic() + 300
    while b.runner.running and time.monotonic() < end:
        s.qapp.processEvents()
        time.sleep(0.02)
    s.pump(5)
    s.grab(b, "batch")
    batch_imgs = sorted((s.tmp / "batch").glob("*.png"))
    montage(batch_imgs, IMG / "batch-results.png", cols=len(batch_imgs),
            labels=[p.stem for p in batch_imgs])
    b.hide()

    print("example pictures")
    # up direction: the same STL with Y up (lying on its back) and Z up
    shots = []
    for upv in ("+Y", "+Z"):
        win.ctl.apply_values([], base="app")
        s.open(bracket, up=upv)
        s.command(f"f3d --up={upv} --grid --axis --anti-aliasing=fxaa")
        win.ctl.set_view("isometric")
        s.pump(5)
        shots += s.render(s.look_job([{"files": [str(bracket)], "out": f"up{upv[1]}.png"}],
                                     size=(720, 520)))
    montage(shots, IMG / "up-direction.png", cols=2,
            labels=["Up = Y: the part is tipped over", "Up = Z: as it was designed"])

    # the built-in presets on the same part
    shots, names = [], []
    for name, path, builtin in config.list_presets(user_dir=s.tmp / "none"):
        win.ctl.apply_values([], base="app")
        s.open(bracket, up="+Z")
        win.ctl.apply_blocks(config.read(path), keep=sorted(config.NOT_IN_PRESETS))
        s.pump(5)
        shots += s.render(s.look_job([{"files": [str(bracket)], "out": f"preset-{name}.png"}],
                                     size=(720, 520)))
        names.append(name)
    win.ctl.apply_values([], base="app")
    s.open(bracket, up="+Z")
    shots.insert(0, s.render(s.look_job([{"files": [str(bracket)], "out": "plain.png"}],
                                        size=(720, 520)))[0])
    montage(shots, IMG / "presets.png", cols=2, labels=["No preset"] + names)

    # named camera views
    shots = []
    from threedopenview.render import VIEW_LABELS
    for v in ("front", "right", "top", "isometric"):
        shots += s.render(s.look_job([{"files": [str(bracket)], "out": f"view-{v}.png"}],
                                     size=(560, 420), view=v))
    montage(shots, IMG / "camera-views.png", cols=4,
            labels=[VIEW_LABELS[v] for v in ("front", "right", "top", "isometric")])

    # turntable
    shots = s.render(s.look_job([{"files": [str(bracket)], "out": "turn.png"}],
                                size=(420, 320), turntable=8))
    montage(sorted(shots), IMG / "turntable.png", cols=4)

    # transparent background over a chequerboard, to show it is see-through
    out = s.render(s.look_job([{"files": [str(bracket)], "out": "transp.png"}],
                              size=(720, 520), transparent=True))[0]
    from PIL import Image
    fg = Image.open(out).convert("RGBA")
    bg = Image.new("RGBA", fg.size, "white")
    sq = 24
    for y in range(0, fg.size[1], sq):
        for x in range(0, fg.size[0], sq):
            if (x // sq + y // sq) % 2:
                bg.paste((205, 205, 205, 255), (x, y, x + sq, y + sq))
    Image.alpha_composite(bg, fg).convert("RGB").save(IMG / "transparent.png", optimize=True)
    print("   docs/user-guide/images/transparent.png")

    # scientific colouring: the sample's temperature array
    win.ctl.apply_values([], base="app")
    win.open_sample()
    s.pump(10, wait=1.5)
    s.view_image(IMG / "scivis.png")
    print("   docs/user-guide/images/scivis.png")

    win.close()
    shutil.rmtree(s.tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
