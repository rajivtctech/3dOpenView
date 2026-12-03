# SPDX-License-Identifier: GPL-3.0-or-later
"""Settings › Default 3D Viewer… (SPEC F-12)."""
from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QHBoxLayout,
                               QHeaderView, QLabel, QMessageBox, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

from . import integration as ig

WINDOWS = os.name == "nt"


class DefaultViewerDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.win = window
        self.setWindowTitle("Default 3D Viewer")
        self.resize(780, 620)
        lay = QVBoxLayout(self)
        if WINDOWS:
            text = ("3dOpenView can register itself for these file types, for your user "
                    "account only. Windows then offers it under <i>Open with</i>. To make it "
                    "the <b>default</b>, Windows asks you to confirm in Settings › Default apps "
                    "— the button below opens that page at 3dOpenView.")
        else:
            text = ("Choose the file types 3dOpenView should open when you double-click them. "
                    "This changes only your user account. Types your system already uses for "
                    "something else are unticked; tick them only if you never use those other "
                    "files.")
        intro = QLabel(text)
        intro.setWordWrap(True)
        lay.addWidget(intro)

        self.types = ig.file_types()
        self.globs = {} if WINDOWS else ig.system_globs()
        kinds = {t.ext: "new" for t in self.types} if WINDOWS else ig.classify(self.types, self.globs)
        chosen = {t.ext for t in self.types} if WINDOWS else ig.default_choice(self.types, self.globs)
        current = {} if WINDOWS else ig.current_defaults(
            sorted({m for t in self.types for m in self.globs.get(t.ext, [])}))

        cols = ["", "Extension", "Format"] + ([] if WINDOWS else ["Now", "Opens with now"])
        self.table = QTableWidget(len(self.types), len(cols))
        self.table.setHorizontalHeaderLabels(cols)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        h = self.table.horizontalHeader()
        for i in range(len(cols)):
            h.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        h.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        for r, t in enumerate(self.types):
            box = QTableWidgetItem()
            box.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            box.setCheckState(Qt.CheckState.Checked if t.ext in chosen else Qt.CheckState.Unchecked)
            self.table.setItem(r, 0, box)
            self.table.setItem(r, 1, QTableWidgetItem(f".{t.ext}"))
            self.table.setItem(r, 2, QTableWidgetItem(t.description))
            if not WINDOWS:
                sys_mimes = self.globs.get(t.ext) or []
                state = {"known": "known 3D type", "new": "not known yet",
                         "conflict": f"used for {', '.join(sys_mimes)}"}[kinds[t.ext]]
                self.table.setItem(r, 3, QTableWidgetItem(state))
                app = next((current[m] for m in sys_mimes if current.get(m)), "")
                self.table.setItem(r, 4, QTableWidgetItem(
                    "3dOpenView" if app == f"{ig.APP_ID}.desktop" else app.removesuffix(".desktop")))
        lay.addWidget(self.table, 1)

        row = QHBoxLayout()
        for text, state in (("Tick All", Qt.CheckState.Checked),
                            ("Untick All", Qt.CheckState.Unchecked)):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, s=state: self._tick_all(s))
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        if WINDOWS:
            main = bb.addButton("Register and Open Windows Settings",
                                QDialogButtonBox.ButtonRole.AcceptRole)
            main.clicked.connect(lambda: self._register(True))
            offer = bb.addButton("Register Only", QDialogButtonBox.ButtonRole.ActionRole)
            offer.clicked.connect(lambda: self._register(False))
        else:
            main = bb.addButton("Make 3dOpenView the Default", QDialogButtonBox.ButtonRole.AcceptRole)
            main.clicked.connect(lambda: self._register(True))
            offer = bb.addButton("Only Offer It (Open With)", QDialogButtonBox.ButtonRole.ActionRole)
            offer.clicked.connect(lambda: self._register(False))
        remove = bb.addButton("Remove", QDialogButtonBox.ButtonRole.DestructiveRole)
        remove.clicked.connect(self._remove)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _tick_all(self, state):
        for r in range(self.table.rowCount()):
            self.table.item(r, 0).setCheckState(state)

    def chosen(self) -> set[str]:
        return {t.ext for r, t in enumerate(self.types)
                if self.table.item(r, 0).checkState() == Qt.CheckState.Checked}

    def _register(self, set_default: bool):
        chosen = self.chosen()
        if not chosen:
            QMessageBox.information(self, self.windowTitle(), "Tick at least one file type.")
            return
        try:
            lines = ig.register(chosen, set_default)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, self.windowTitle(), f"Could not register:\n{exc}")
            return
        QMessageBox.information(self, self.windowTitle(), "\n".join(lines))
        self.accept()

    def _remove(self):
        if QMessageBox.question(self, self.windowTitle(),
                                "Remove 3dOpenView's file associations for your account?") \
                != QMessageBox.StandardButton.Yes:
            return
        lines = ig.unregister()
        QMessageBox.information(self, self.windowTitle(), "\n".join(lines) or "Nothing to remove.")
        self.accept()
