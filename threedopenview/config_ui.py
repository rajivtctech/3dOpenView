# SPDX-License-Identifier: GPL-3.0-or-later
"""Dialogs and menus for settings files and presets (SPEC F-5, F-8)."""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QAction, QBrush, QColor, QDesktopServices
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QDialogButtonBox,
                               QFileDialog, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
                               QLineEdit, QListWidget, QMenu, QMessageBox, QPushButton,
                               QSplitter, QTableWidget, QTableWidgetItem, QTabWidget,
                               QTextBrowser, QVBoxLayout, QWidget)

from . import config

JSON_FILTER = "F3D settings files (*.json);;All files (*)"
_NUMBER = re.compile(r"^-?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?$")


def cell_to_json(text: str):
    """Table cell text → JSON value: true/false, numbers, JSON lists, else a string."""
    t = text.strip()
    if t in ("true", "false"):
        return t == "true"
    if _NUMBER.match(t):
        return float(t) if any(c in t for c in ".eE") else int(t)
    if t.startswith("["):
        try:
            return json.loads(t)
        except json.JSONDecodeError:
            pass
    return text


def json_to_cell(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, list):
        return json.dumps(v)
    return str(v)


def report(parent, title: str, problems: list[str], ok_text: str):
    if problems:
        QMessageBox.warning(parent, title, "Applied, except:\n\n• " + "\n• ".join(problems))
    elif hasattr(parent, "statusBar"):
        parent.statusBar().showMessage(ok_text, 5000)


class KeyValueTable(QTableWidget):
    def __init__(self, headers, parent=None):
        super().__init__(0, 2, parent)
        self.setHorizontalHeaderLabels(headers)
        self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.horizontalHeader().setStretchLastSection(True)
        self.verticalHeader().setVisible(False)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

    def set_items(self, d: dict):
        self.blockSignals(True)
        self.setRowCount(0)
        for k, v in d.items():
            self.add_row(k, json_to_cell(v))
        self.blockSignals(False)

    def add_row(self, k="", v=""):
        r = self.rowCount()
        self.insertRow(r)
        self.setItem(r, 0, QTableWidgetItem(k))
        self.setItem(r, 1, QTableWidgetItem(v))
        return r

    def items_dict(self) -> dict:
        out = {}
        for r in range(self.rowCount()):
            k = (self.item(r, 0).text() if self.item(r, 0) else "").strip()
            if k:
                out[k] = cell_to_json(self.item(r, 1).text() if self.item(r, 1) else "")
        return out

    def remove_selected(self):
        for r in sorted({i.row() for i in self.selectedIndexes()}, reverse=True):
            self.removeRow(r)


class ConfigEditor(QDialog):
    """Edit an F3D settings file: blocks (with match rules), options and bindings."""

    def __init__(self, window, path: str | None = None):
        super().__init__(window)
        self.win, self.ctl = window, window.ctl
        self.path: Path | None = None
        self.blocks: list[config.Block] = [config.Block()]
        self.current = -1
        self.dirty = False
        self.resize(900, 560)

        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        for text, slot in (("Open…", self.open_dialog), ("Save", self.save),
                           ("Save As…", self.save_as)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            top.addWidget(b)
        top.addStretch(1)
        self.apply_btn = QPushButton("Apply to view")
        self.apply_btn.setToolTip("Show the current model with this file's settings, as "
                                  "`f3d --config=<this file>` would")
        self.apply_btn.clicked.connect(self.apply_to_view)
        top.addWidget(self.apply_btn)
        lay.addLayout(top)

        split = QSplitter()
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.addWidget(QLabel("Blocks (later blocks win)"))
        self.block_list = QListWidget()
        self.block_list.currentRowChanged.connect(self._select)
        ll.addWidget(self.block_list, 1)
        bl = QHBoxLayout()
        for text, slot in (("Add", self.add_block), ("Remove", self.remove_block),
                           ("▲", lambda: self.move_block(-1)), ("▼", lambda: self.move_block(1))):
            b = QPushButton(text)
            b.clicked.connect(slot)
            bl.addWidget(b)
        ll.addLayout(bl)
        split.addWidget(left)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        mrow = QHBoxLayout()
        mrow.addWidget(QLabel("Applies to:"))
        self.match_type = QComboBox()
        self.match_type.addItem("all files", "")
        for t in config.MATCH_TYPES:
            self.match_type.addItem({"regex": "files matching (regular expression)",
                                     "glob": "files matching (wildcards)",
                                     "exact": "this exact file"}[t], t)
        self.match = QLineEdit()
        self.match.setPlaceholderText(r"e.g. .*\.stl   or   *.gl{tf,b}")
        mrow.addWidget(self.match_type)
        mrow.addWidget(self.match, 1)
        rl.addLayout(mrow)
        self.match_hint = QLabel()
        self.match_hint.setStyleSheet("color: palette(placeholder-text);")
        rl.addWidget(self.match_hint)
        self.tabs = QTabWidget()
        self.options = KeyValueTable(["Option", "Value"])
        self.bindings = KeyValueTable(["Key", "Command(s)"])
        for table, name, adder in ((self.options, "Options", True), (self.bindings, "Key bindings", False)):
            page = QWidget()
            pl = QVBoxLayout(page)
            pl.addWidget(table, 1)
            row = QHBoxLayout()
            add = QPushButton("Add row")
            add.clicked.connect(lambda _=False, t=table: (t.add_row(), self._touch()))
            rem = QPushButton("Remove rows")
            rem.clicked.connect(lambda _=False, t=table: (t.remove_selected(), self._touch()))
            row.addWidget(add)
            row.addWidget(rem)
            if adder:
                cur = QPushButton("Add current settings")
                cur.setToolTip("Add every setting that differs from F3D's defaults")
                cur.clicked.connect(self.add_current)
                row.addWidget(cur)
            row.addStretch(1)
            pl.addLayout(row)
            self.tabs.addTab(page, name)
        rl.addWidget(self.tabs, 1)
        split.addWidget(right)
        split.setSizes([260, 640])
        lay.addWidget(split, 1)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

        self.options.itemChanged.connect(self._option_changed)
        self.bindings.itemChanged.connect(lambda _i: self._touch())
        self.match.textEdited.connect(lambda _t: self._touch())
        self.match_type.currentIndexChanged.connect(lambda _i: self._touch())

        if path:
            self.load(path)
        else:
            self._refresh_list()
            self.block_list.setCurrentRow(0)
            self._title()

    # --- model ⇄ widgets ---------------------------------------------------------------------
    def _store(self):
        if 0 <= self.current < len(self.blocks):
            b = self.blocks[self.current]
            b.match_type = self.match_type.currentData() or "regex"
            b.match = self.match.text().strip() if self.match_type.currentData() else None
            b.options = self.options.items_dict()
            b.bindings = self.bindings.items_dict()

    def _select(self, row: int):
        self._store()
        self.current = row
        if not 0 <= row < len(self.blocks):
            return
        b = self.blocks[row]
        for w in (self.match_type, self.match):
            w.blockSignals(True)
        self.match_type.setCurrentIndex(self.match_type.findData(b.match_type if b.match else ""))
        self.match.setText(b.match or "")
        for w in (self.match_type, self.match):
            w.blockSignals(False)
        self.options.set_items(b.options)
        self.bindings.set_items(b.bindings)
        self._check_names()
        self._update_hint()

    def _block_label(self, i: int, b: config.Block) -> str:
        where = "all files" if not b.match else f"{b.match_type}: {b.match}"
        return f"{i + 1}. {where} ({len(b.options)} options)"

    def _refresh_list(self):
        row = self.block_list.currentRow()
        self.block_list.blockSignals(True)
        self.block_list.clear()
        for i, b in enumerate(self.blocks):
            self.block_list.addItem(self._block_label(i, b))
        self.block_list.blockSignals(False)
        if 0 <= row < len(self.blocks):
            self.block_list.setCurrentRow(row)

    def _touch(self):
        self.dirty = True
        self._store()
        item = self.block_list.item(self.current)
        if item:
            item.setText(self._block_label(self.current, self.blocks[self.current]))
        self._update_hint()
        self._title()

    def _update_hint(self):
        f = self.win.viewport.current_file
        if not 0 <= self.current < len(self.blocks) or not f:
            self.match_hint.setText("")
            return
        hit = config.matches(self.blocks[self.current], f)
        self.match_hint.setText(f"{'Applies' if hit else 'Does not apply'} to the open file "
                                f"{Path(f).name}.")

    def _option_changed(self, _item):
        self._check_names()
        self._touch()

    def _check_names(self):
        self.options.blockSignals(True)
        for r in range(self.options.rowCount()):
            it = self.options.item(r, 0)
            if it is None or not it.text().strip():
                continue
            key, _ = config.resolve(it.text().strip())
            it.setForeground(QBrush() if key else QBrush(QColor("#e05050")))
            it.setToolTip("" if key else "F3D has no option with this name")
        self.options.blockSignals(False)

    def _title(self):
        name = self.path.name if self.path else "untitled"
        self.setWindowTitle(f"Settings file — {name}{' •' if self.dirty else ''}")

    # --- actions -----------------------------------------------------------------------------
    def load(self, path):
        try:
            blocks = config.read(path)
        except (OSError, config.ConfigError) as exc:
            QMessageBox.warning(self, "Settings file", str(exc))
            return
        self.path = Path(path)
        self.blocks = blocks or [config.Block()]
        self.current = -1
        self.dirty = False
        self._refresh_list()
        self.block_list.setCurrentRow(0)
        self._title()

    def open_dialog(self):
        if not self._maybe_save():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open settings file",
                                              str(self.path.parent if self.path else Path.home()),
                                              JSON_FILTER)
        if path:
            self.load(path)

    def save(self) -> bool:
        if self.path is None:
            return self.save_as()
        self._store()
        unknown = [n for b in self.blocks for n in b.options if config.resolve(n)[0] is None]
        if unknown and QMessageBox.question(
                self, "Save", "F3D does not know these options:\n" + "\n".join(unknown)
                + "\n\nSave anyway?") != QMessageBox.StandardButton.Yes:
            return False
        try:
            backup = config.write(self.path, self.blocks)
        except OSError as exc:
            QMessageBox.warning(self, "Save", str(exc))
            return False
        self.dirty = False
        self._title()
        self.win.statusBar().showMessage(
            f"Saved {self.path}" + (f" (previous version: {backup.name})" if backup else ""), 6000)
        return True

    def save_as(self) -> bool:
        path, _ = QFileDialog.getSaveFileName(self, "Save settings file",
                                              str(self.path or Path.home() / "f3d-settings.json"),
                                              JSON_FILTER)
        if not path:
            return False
        self.path = Path(path if path.endswith(".json") else path + ".json")
        return self.save()

    def add_block(self):
        self._store()
        self.blocks.append(config.Block())
        self._refresh_list()
        self.block_list.setCurrentRow(len(self.blocks) - 1)
        self._touch()

    def remove_block(self):
        if len(self.blocks) <= 1 or not 0 <= self.current < len(self.blocks):
            return
        del self.blocks[self.current]
        self.current = -1
        self._refresh_list()
        self.block_list.setCurrentRow(0)
        self.dirty = True
        self._title()

    def move_block(self, delta: int):
        i, j = self.current, self.current + delta
        if not (0 <= i < len(self.blocks) and 0 <= j < len(self.blocks)):
            return
        self._store()
        self.blocks[i], self.blocks[j] = self.blocks[j], self.blocks[i]
        self.current = -1
        self._refresh_list()
        self.block_list.setCurrentRow(j)
        self.dirty = True
        self._title()

    def add_current(self):
        self._store()
        opts = dict(self.blocks[self.current].options)
        opts.update(config.state_block(self.ctl).options)
        self.blocks[self.current].options = opts
        self.options.set_items(opts)
        self._check_names()
        self._touch()

    def apply_to_view(self):
        self._store()
        report(self.win, "Settings file", self.ctl.apply_blocks(self.blocks),
               "Settings file applied to the view")

    def _maybe_save(self) -> bool:
        if not self.dirty:
            return True
        r = QMessageBox.question(self, "Settings file", "Save the changes to this file?",
                                 QMessageBox.StandardButton.Save
                                 | QMessageBox.StandardButton.Discard
                                 | QMessageBox.StandardButton.Cancel)
        if r == QMessageBox.StandardButton.Save:
            return self.save()
        return r == QMessageBox.StandardButton.Discard

    def reject(self):
        if self._maybe_save():
            super().reject()


class F3DConfigLocations(QDialog):
    """Where the f3d program looks for settings files, and which exist (SPEC F-5)."""

    def __init__(self, window):
        super().__init__(window)
        self.win = window
        self.setWindowTitle("Where f3d looks for settings")
        self.resize(760, 420)
        lay = QVBoxLayout(self)
        inst = config.f3d_install_dir()
        exe = f"f3d program: {html.escape(str(inst / 'bin/f3d'))}" if inst else \
            "No f3d program found on the PATH (3dOpenView uses its own built-in F3D)."
        info = QTextBrowser()
        rows = []
        self.existing = []
        for p, ok in config.f3d_config_files():
            rows.append(f"<tr><td>{'✔' if ok else '—'}</td><td><code>{html.escape(str(p))}"
                        f"</code></td></tr>")
            if ok:
                self.existing.append(p)
        info.setHtml(
            f"<p>{exe}</p><p>The f3d program reads these in order; later ones win. "
            "3dOpenView itself does not read them, so the view here is not affected unless "
            "you load one. To run f3d without them, add <code>--no-config</code> to the "
            "command.</p><table cellspacing=4>" + "".join(rows) + "</table>"
            + ("" if self.existing else "<p><i>None of them exists on this computer.</i></p>"))
        lay.addWidget(info, 1)
        row = QHBoxLayout()
        self.pick = QComboBox()
        for p in self.existing:
            self.pick.addItem(str(p), str(p))
        row.addWidget(self.pick, 1)
        for text, slot in (("Apply to view", self._apply), ("Edit…", self._edit)):
            b = QPushButton(text)
            b.setEnabled(bool(self.existing))
            b.clicked.connect(slot)
            row.addWidget(b)
        lay.addLayout(row)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _apply(self):
        try:
            blocks = config.read(self.pick.currentData())
        except (OSError, config.ConfigError) as exc:
            QMessageBox.warning(self, "Settings", str(exc))
            return
        report(self.win, "Settings", self.win.ctl.apply_blocks(blocks), "Applied to the view")

    def _edit(self):
        p = Path(self.pick.currentData())
        if p.is_dir():
            files = sorted(p.glob("*.json"))
            if not files:
                return
            p = files[0]
        ConfigEditor(self.win, str(p)).exec()


class PresetMenu(QMenu):
    """Presets: built-in and the user's own, applied in one step (SPEC F-8)."""

    def __init__(self, window):
        super().__init__("&Presets", window)
        self.win = window
        self.aboutToShow.connect(self.rebuild)
        self.rebuild()

    def rebuild(self):
        self.clear()
        presets = config.list_presets()
        for name, path, builtin in presets:
            a = self.addAction(name + ("" if not builtin else "  (built in)"))
            a.setToolTip(str(path))
            a.triggered.connect(lambda _=False, p=path, n=name: self.apply(n, p))
        self.addSeparator()
        save = self.addAction("Save Current as Preset…")
        save.triggered.connect(self.save_current)
        own = [(n, p) for n, p, b in presets if not b]
        delete = self.addMenu("Delete Preset")
        delete.setEnabled(bool(own))
        for name, path in own:
            a = delete.addAction(name)
            a.triggered.connect(lambda _=False, p=path, n=name: self.delete(n, p))
        folder = self.addAction("Open Presets Folder")
        folder.triggered.connect(self.open_folder)

    def apply(self, name: str, path: Path):
        try:
            blocks = config.read(path)
        except (OSError, config.ConfigError) as exc:
            QMessageBox.warning(self.win, "Preset", str(exc))
            return
        report(self.win, f"Preset “{name}”",
               self.win.ctl.apply_blocks(blocks, keep=sorted(config.NOT_IN_PRESETS)),
               f"Preset “{name}” applied")

    def save_current(self):
        name, ok = QInputDialog.getText(self.win, "Save preset",
                                        "Name for the current look (colours, display, "
                                        "lighting — not the camera or file):")
        if not ok:
            return
        try:
            name = config.safe_name(name)
        except config.ConfigError as exc:
            QMessageBox.warning(self.win, "Save preset", str(exc))
            return
        path = config.preset_dir() / f"{name}.json"
        if path.exists() and QMessageBox.question(
                self.win, "Save preset", f"Replace the preset “{name}”?") \
                != QMessageBox.StandardButton.Yes:
            return
        block = config.state_block(self.win.ctl, for_preset=True)
        try:
            config.write(path, [block])
        except OSError as exc:
            QMessageBox.warning(self.win, "Save preset", str(exc))
            return
        self.win.statusBar().showMessage(
            f"Preset “{name}” saved ({len(block.options)} settings). It also works with "
            f"f3d --config=\"{path}\"", 8000)

    def delete(self, name: str, path: Path):
        if QMessageBox.question(self.win, "Delete preset", f"Delete the preset “{name}”?") \
                == QMessageBox.StandardButton.Yes:
            path.unlink(missing_ok=True)
            self.win.statusBar().showMessage(f"Preset “{name}” deleted", 4000)

    def open_folder(self):
        d = config.preset_dir()
        d.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(d)))


def add_settings_menu(window) -> QMenu:
    """The Settings menu: load/save/edit settings files, f3d's locations, presets."""
    m = window.menuBar().addMenu("&Settings")

    def load():
        path, _ = QFileDialog.getOpenFileName(window, "Load settings file",
                                              window.prefs.value("configDir", str(Path.home())),
                                              JSON_FILTER)
        if not path:
            return
        window.prefs.setValue("configDir", str(Path(path).parent))
        try:
            blocks = config.read(path)
        except (OSError, config.ConfigError) as exc:
            QMessageBox.warning(window, "Load settings file", str(exc))
            return
        report(window, "Load settings file", window.ctl.apply_blocks(blocks),
               f"Settings from {Path(path).name} applied")

    def save():
        path, _ = QFileDialog.getSaveFileName(
            window, "Save settings file",
            str(Path(window.prefs.value("configDir", str(Path.home()))) / "f3d-settings.json"),
            JSON_FILTER)
        if not path:
            return
        path = path if path.endswith(".json") else path + ".json"
        window.prefs.setValue("configDir", str(Path(path).parent))
        block = config.state_block(window.ctl)
        try:
            backup = config.write(path, [block])
        except OSError as exc:
            QMessageBox.warning(window, "Save settings file", str(exc))
            return
        window.statusBar().showMessage(
            f"Saved {len(block.options)} settings to {path}"
            + (f" (previous version: {Path(backup).name})" if backup else "")
            + f" — use with f3d --config=\"{path}\"", 8000)

    for text, slot, key in (("&Load Settings File…", load, "Ctrl+L"),
                            ("&Save Settings File…", save, "Ctrl+Shift+S"),
                            ("&Edit Settings File…", lambda: ConfigEditor(window).exec(), None),
                            ("Where f3d Looks for Settings…",
                             lambda: F3DConfigLocations(window).exec(), None)):
        a = QAction(text, window)
        if key:
            a.setShortcut(key)
        a.triggered.connect(slot)
        m.addAction(a)
    m.addSeparator()
    reset = QAction("Reset All Settings", window)
    reset.setToolTip("Back to how 3dOpenView starts")
    reset.triggered.connect(lambda: window.ctl.apply_values([], base="app"))
    m.addAction(reset)
    m.addSeparator()
    window.preset_menu = PresetMenu(window)
    m.addMenu(window.preset_menu)
    m.addSeparator()
    dv = QAction("Default 3D &Viewer…", window)
    dv.setToolTip("Open 3D files with 3dOpenView when you double-click them")

    def default_viewer():
        from .integration_ui import DefaultViewerDialog
        DefaultViewerDialog(window).exec()

    dv.triggered.connect(default_viewer)
    m.addAction(dv)
    return m
