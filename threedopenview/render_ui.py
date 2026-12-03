# SPDX-License-Identifier: GPL-3.0-or-later
"""Save Image (SPEC F-6) and Batch Render (F-7) dialogs, and the worker-process runner."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from PySide6.QtCore import QObject, QProcess, QStandardPaths, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                               QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QMessageBox, QPlainTextEdit, QProgressBar, QPushButton,
                               QSpinBox, QVBoxLayout, QWidget)

from . import files as filesmod
from . import render

SIZE_PRESETS = [(1280, 720), (1920, 1080), (3840, 2160), (1080, 1080), (2048, 2048),
                (800, 600), (256, 256)]
UP_CHOICES = [("", "Each file's own (Z for CAD and 3D printing, Y for glTF …)"),
              ("+Z", "+Z for every file"), ("+Y", "+Y for every file"),
              ("+X", "+X for every file"), ("-Z", "-Z for every file"),
              ("-Y", "-Y for every file")]


class RenderRunner(QObject):
    """Runs one render job in the worker process and reports what happens."""

    progress = Signal(int, int, dict)   # items finished, total, the item event
    finished = Signal(dict)             # summary, see _summary

    def __init__(self, parent=None):
        super().__init__(parent)
        # One QProcess for the runner's life, restarted per job. Deleting a finished
        # QProcess with deleteLater crashed the app when it quit before the deferred
        # delete ran (seen at M4).
        self.proc = QProcess(self)
        self.proc.readyReadStandardOutput.connect(self._read)
        self.proc.readyReadStandardError.connect(self._read_err)
        self.proc.finished.connect(self._finished)
        self.proc.errorOccurred.connect(self._error)
        self._active = False
        self._buf = b""
        self._job_file = None
        self._reset({})

    def _reset(self, job):
        self.job, self.total, self.done = job, len(job.get("items", [])), 0
        self.outputs, self.errors, self.skipped, self.problems = [], [], 0, []
        self.cancelled = False
        self._stderr = b""

    @property
    def running(self) -> bool:
        return self._active

    def start(self, job: dict) -> None:
        if self.running:
            raise RuntimeError("a render is already running")
        self._reset(job)
        fd, path = tempfile.mkstemp(prefix="3dopenview-job-", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(job, fh)
        self._job_file = path
        prog, args = render.worker_command(path)
        self._buf = b""
        self._active = True
        self.proc.start(prog, args)

    def cancel(self) -> None:
        if self.running:
            self.cancelled = True
            self.proc.kill()

    def wait(self, msecs: int = 120000) -> bool:
        """For tests and shutdown: block until the worker ends."""
        return not self._active or self.proc.waitForFinished(msecs)

    def _read_err(self):
        self._stderr = (self._stderr + bytes(self.proc.readAllStandardError()))[-4000:]

    def _read(self):
        self._buf += bytes(self.proc.readAllStandardOutput())
        *lines, self._buf = self._buf.split(b"\n")
        for raw in lines:
            line = raw.decode("utf-8", "replace")
            if not line.startswith(render.PREFIX):
                continue
            ev = json.loads(line[len(render.PREFIX):])
            if ev["event"] == "start":
                self.total = ev["n"]
                self.problems = ev.get("problems", [])
            elif ev["event"] == "item":
                self.done += 1
                if ev.get("error"):
                    self.errors.append((ev["files"], ev["error"]))
                elif ev.get("skipped"):
                    self.skipped += 1
                else:
                    self.outputs += ev["outputs"]
                self.progress.emit(self.done, self.total, ev)

    def _error(self, err):
        if err == QProcess.ProcessError.FailedToStart:
            self.errors.append(([], "The render process could not be started."))
            self._finished(-1, None)

    def _finished(self, code, _status):
        if not self._active:
            return
        self._read()
        self._active = False
        if self._job_file:
            Path(self._job_file).unlink(missing_ok=True)
            self._job_file = None
        if self.cancelled:   # a killed worker may leave one half-written image
            dirs = {p.parent for it in self.job.get("items", [])
                    for p in render.outputs_for(self.job, it)}
            for d in dirs:
                for part in d.glob("*.png.part"):
                    part.unlink(missing_ok=True)
        crashed = not self.cancelled and self.done < self.total and code != 0
        if crashed:
            tail = self._stderr.decode("utf-8", "replace").strip().splitlines()[-1:] or [""]
            self.errors.append(([], f"The render process stopped unexpectedly. {tail[0]}"))
        self.finished.emit(self._summary())

    def _summary(self) -> dict:
        return {"total": self.total, "done": self.done, "outputs": list(self.outputs),
                "errors": list(self.errors), "skipped": self.skipped,
                "problems": list(self.problems), "cancelled": self.cancelled}


def default_pictures_dir() -> Path:
    d = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
    return Path(d or Path.home()) / "3dOpenView"


class SizeRow(QWidget):
    def __init__(self, w: int, h: int, current: tuple[int, int] | None = None, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.w, self.h = QSpinBox(), QSpinBox()
        for sb, v in ((self.w, w), (self.h, h)):
            sb.setRange(16, 16384)
            sb.setValue(v)
            sb.setSuffix(" px")
        self.presets = QComboBox()
        self.presets.addItem("Sizes…", None)
        if current:
            self.presets.addItem(f"Same as the view ({current[0]} × {current[1]})", current)
        for p in SIZE_PRESETS:
            self.presets.addItem(f"{p[0]} × {p[1]}", p)
        self.presets.activated.connect(self._pick)
        lay.addWidget(self.w)
        lay.addWidget(QLabel("×"))
        lay.addWidget(self.h)
        lay.addWidget(self.presets, 1)

    def _pick(self, i):
        p = self.presets.itemData(i)
        if p:
            self.w.setValue(p[0])
            self.h.setValue(p[1])
        self.presets.setCurrentIndex(0)

    def size(self) -> tuple[int, int]:
        return self.w.value(), self.h.value()


def view_combo(with_camera: bool, current: str) -> QComboBox:
    c = QComboBox()
    for key in (("camera",) if with_camera else ()) + render.VIEWS:
        c.addItem(render.VIEW_LABELS[key], key)
    c.setCurrentIndex(max(0, c.findData(current)))
    return c


def look_options(window) -> tuple[dict, bool]:
    """The main window's current look, and whether the file name is shown."""
    opts = render.engine_options(window.viewport.engine)
    return opts, bool(opts.get("ui.filename"))


class SaveImageDialog(QDialog):
    """Save the view as a PNG at any size, with or without background (SPEC F-6)."""

    def __init__(self, window):
        super().__init__(window)
        self.win = window
        self.setWindowTitle("Save Image")
        vp = window.viewport
        r = vp.devicePixelRatioF()
        cur = (max(16, round(vp.width() * r)), max(16, round(vp.height() * r)))
        prefs = window.prefs
        lay = QFormLayout(self)
        row = QHBoxLayout()
        stem = Path(vp.current_file).stem if vp.current_file else "view"
        start = Path(prefs.value("imageDir", str(default_pictures_dir()))) / f"{stem}.png"
        self.path = QLineEdit(str(start))
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._browse)
        row.addWidget(self.path, 1)
        row.addWidget(browse)
        lay.addRow("Save as:", row)
        self.size_row = SizeRow(*cur, current=cur)
        lay.addRow("Size:", self.size_row)
        self.view = view_combo(True, "camera")
        self.view.setToolTip("Current camera: exactly what you see. The others turn the camera "
                             "to that side and fit the whole model.")
        lay.addRow("Camera:", self.view)
        self.transparent = QCheckBox("Transparent background")
        self.transparent.setToolTip("Only the model is drawn; the background is left see-through "
                                    "(for slides and documents).")
        lay.addRow("", self.transparent)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Save
                              | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addRow(bb)

    def _browse(self):
        p, _ = QFileDialog.getSaveFileName(self, "Save image", self.path.text(),
                                           "PNG images (*.png)")
        if p:
            self.path.setText(p if p.lower().endswith(".png") else p + ".png")

    def job(self) -> dict:
        vp = self.win.viewport
        opts, show_name = look_options(self.win)
        view = self.view.currentData()
        cam = render.camera_state(vp.engine.window.camera) if view == "camera" else None
        out = self.path.text().strip()
        out = out if out.lower().endswith(".png") else out + ".png"
        return render.make_job([{"files": list(vp.current_files), "out": out}],
                               size=self.size_row.size(), options=opts, view=view, camera=cam,
                               up=vp.up, transparent=self.transparent.isChecked(),
                               filename_info=show_name)

    def accept(self):
        if not self.path.text().strip():
            return
        job = self.job()
        self.win.prefs.setValue("imageDir", str(Path(job["items"][0]["out"]).parent))
        super().accept()
        self.win.start_render(job, "Saving image")


class BatchDialog(QDialog):
    """Render one PNG (or a turntable) per model with the current look (SPEC F-7)."""

    def __init__(self, window):
        super().__init__(window)
        self.win = window
        self.runner = RenderRunner(self)
        self.runner.progress.connect(self._progress)
        self.runner.finished.connect(self._finished)
        self.setWindowTitle("Batch Render")
        self.resize(720, 640)
        prefs = window.prefs
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Models"))
        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        lay.addWidget(self.list, 1)
        row = QHBoxLayout()
        self.recursive = QCheckBox("Include subfolders")
        for text, slot in (("Add Files…", self._add_files), ("Add Folder…", self._add_folder),
                           ("Add Open Files", self._add_open), ("Remove", self._remove),
                           ("Clear", self.list.clear)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addWidget(self.recursive)
        row.addStretch(1)
        lay.addLayout(row)

        form = QFormLayout()
        orow = QHBoxLayout()
        self.out_dir = QLineEdit(prefs.value("batchDir", str(default_pictures_dir())))
        ob = QPushButton("Browse…")
        ob.clicked.connect(self._browse_out)
        orow.addWidget(self.out_dir, 1)
        orow.addWidget(ob)
        form.addRow("Save images in:", orow)
        self.size_row = SizeRow(800, 600)
        form.addRow("Size:", self.size_row)
        self.view = view_combo(False, "isometric")
        form.addRow("Camera:", self.view)
        self.up = QComboBox()
        for key, label in UP_CHOICES:
            self.up.addItem(label, key)
        form.addRow("Up:", self.up)
        trow = QHBoxLayout()
        self.turntable = QCheckBox("Turntable:")
        self.frames = QSpinBox()
        self.frames.setRange(2, 720)
        self.frames.setValue(36)
        self.frames.setSuffix(" images around the model")
        self.frames.setEnabled(False)
        self.turntable.toggled.connect(self.frames.setEnabled)
        trow.addWidget(self.turntable)
        trow.addWidget(self.frames)
        trow.addStretch(1)
        form.addRow("", trow)
        self.transparent = QCheckBox("Transparent background")
        form.addRow("", self.transparent)
        self.overwrite = QCheckBox("Replace images that already exist")
        self.overwrite.setChecked(True)
        form.addRow("", self.overwrite)
        lay.addLayout(form)
        note = QLabel("Uses the current look from the main window: colours, display, lighting "
                      "and effects. Each image is named after its model.")
        note.setWordWrap(True)
        note.setStyleSheet("color: palette(placeholder-text);")
        lay.addWidget(note)

        self.bar = QProgressBar()
        self.bar.setVisible(False)
        lay.addWidget(self.bar)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(5000)
        self.log.setPlaceholderText("Progress appears here.")
        lay.addWidget(self.log, 1)
        brow = QHBoxLayout()
        self.open_btn = QPushButton("Open Folder")
        self.open_btn.clicked.connect(self._open_out)
        self.start_btn = QPushButton("Start")
        self.start_btn.setDefault(True)
        self.start_btn.clicked.connect(self.start)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.runner.cancel)
        close = QPushButton("Close")
        close.clicked.connect(self.close)
        brow.addWidget(self.open_btn)
        brow.addStretch(1)
        for b in (self.start_btn, self.cancel_btn, close):
            brow.addWidget(b)
        lay.addLayout(brow)

    # --- inputs ------------------------------------------------------------------------------
    def models(self) -> list[str]:
        return [self.list.item(i).text() for i in range(self.list.count())]

    def add_paths(self, paths):
        have = set(self.models())
        found = filesmod.expand(paths, self.win._extensions(), self.recursive.isChecked())
        for f in found:
            if str(f) not in have:
                self.list.addItem(str(f))
                have.add(str(f))
        return len(found)

    def _add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Add models",
                                                self.win.prefs.value("lastDir", str(Path.home())))
        if paths:
            self.add_paths(paths)

    def _add_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Add a folder of models",
                                             self.win.prefs.value("lastDir", str(Path.home())))
        if d and not self.add_paths([d]):
            QMessageBox.information(self, "Batch Render", "No model files in that folder.")

    def _add_open(self):
        self.add_paths(list(self.win.viewport.current_files))

    def _remove(self):
        for it in self.list.selectedItems():
            self.list.takeItem(self.list.row(it))

    def _browse_out(self):
        d = QFileDialog.getExistingDirectory(self, "Save images in", self.out_dir.text())
        if d:
            self.out_dir.setText(d)

    def _open_out(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        d = Path(self.out_dir.text())
        d.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(d)))

    # --- running -----------------------------------------------------------------------------
    def job(self) -> dict:
        models = self.models()
        opts, show_name = look_options(self.win)
        items = [{"files": [m], "out": n} for m, n in zip(models, render.output_names(models))]
        return render.make_job(items, size=self.size_row.size(), options=opts,
                               out_dir=self.out_dir.text().strip(), view=self.view.currentData(),
                               up=self.up.currentData() or None,
                               transparent=self.transparent.isChecked(),
                               turntable=self.frames.value() if self.turntable.isChecked() else 0,
                               overwrite=self.overwrite.isChecked(), filename_info=show_name)

    def start(self):
        if self.runner.running:
            return
        if not self.models():
            QMessageBox.information(self, "Batch Render", "Add some models first.")
            return
        if not self.out_dir.text().strip():
            return
        self.win.prefs.setValue("batchDir", self.out_dir.text().strip())
        job = self.job()
        self.log.clear()
        self.bar.setRange(0, len(job["items"]))
        self.bar.setValue(0)
        self.bar.setVisible(True)
        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.runner.start(job)

    def _progress(self, done, total, ev):
        self.bar.setMaximum(total)
        self.bar.setValue(done)
        name = Path(ev["files"][0]).name if ev["files"] else "?"
        if ev.get("error"):
            self.log.appendPlainText(f"✗ {name}: {ev['error']}")
        elif ev.get("skipped"):
            self.log.appendPlainText(f"– {name}: image already there, skipped")
        else:
            n = len(ev["outputs"])
            self.log.appendPlainText(f"✓ {name} → {Path(ev['outputs'][0]).name}"
                                     + (f" … ({n} images)" if n > 1 else ""))

    def _finished(self, s):
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        for p in s["problems"]:
            self.log.appendPlainText(f"! setting not used: {p}")
        for f, err in s["errors"]:
            if not f:
                self.log.appendPlainText(f"✗ {err}")
        made = len(s["outputs"])
        head = "Cancelled" if s["cancelled"] else "Finished"
        self.log.appendPlainText(
            f"\n{head}: {s['done']} of {s['total']} models, {made} image(s) saved"
            + (f", {s['skipped']} skipped" if s["skipped"] else "")
            + (f", {len(s['errors'])} failed" if s["errors"] else "") + ".")
        self.win.statusBar().showMessage(f"Batch render {head.lower()}: {made} image(s)", 8000)

    def closeEvent(self, ev):
        if self.runner.running:
            if QMessageBox.question(self, "Batch Render", "Stop the batch render?") \
                    != QMessageBox.StandardButton.Yes:
                ev.ignore()
                return
            self.runner.cancel()
            self.runner.wait(5000)
        super().closeEvent(ev)
