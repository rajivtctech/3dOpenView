# SPDX-License-Identifier: GPL-3.0-or-later
"""Editor widgets for settings, one per F3D value type.

Every editor emits `edited(value)` where value is either a Python value of the option's
type, `Text(str)` for free text that F3D's own parser must interpret, or `UNSET` to
return an optional option to "the model's own value". `show(value)` displays a value
without emitting.
"""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QDoubleValidator, QIntValidator
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDoubleSpinBox,
                               QFileDialog, QHBoxLayout, QLineEdit, QPushButton, QSpinBox,
                               QToolButton, QWidget)

from .catalogue import Setting
from .values import fmt_direction, format_value


@dataclass(frozen=True)
class Text:
    """Free text to be parsed by F3D (colormaps, vectors, transforms …)."""
    text: str


class _Unset:
    def __repr__(self):
        return "UNSET"


UNSET = _Unset()
MODEL_VALUE = "(model's own value)"

DIRECTIONS = ("+X", "-X", "+Y", "-Y", "+Z", "-Z")


class Editor(QWidget):
    edited = Signal(object)
    wide = False  # wide editors go on their own line under the tip

    def __init__(self, setting: Setting, parent=None):
        super().__init__(parent)
        self.setting = setting
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.setSpacing(4)

    def show(self, value):  # noqa: A003 — Qt's show() is not used on editors
        raise NotImplementedError


class BoolEditor(Editor):
    def __init__(self, s, parent=None):
        super().__init__(s, parent)
        self.box = QCheckBox()
        self.box.setTristate(s.optional)
        if s.optional:
            self.box.setToolTip("Partly ticked = the model's own value")
        self.box.setAccessibleName(s.label)
        self._lay.addWidget(self.box)
        self.box.clicked.connect(self._clicked)

    def _clicked(self):
        st = self.box.checkState()
        if self.setting.optional and st == Qt.CheckState.PartiallyChecked:
            # tri-state cycles unchecked -> partial -> checked; skip partial when clicking
            self.box.setCheckState(Qt.CheckState.Checked)
            st = Qt.CheckState.Checked
        self.edited.emit(st == Qt.CheckState.Checked)

    def show(self, value):
        self.box.blockSignals(True)
        if value is None and self.setting.optional:
            self.box.setCheckState(Qt.CheckState.PartiallyChecked)
        else:
            self.box.setCheckState(Qt.CheckState.Checked if value else Qt.CheckState.Unchecked)
        self.box.blockSignals(False)


class EnumEditor(Editor):
    def __init__(self, s, parent=None):
        super().__init__(s, parent)
        self.box = QComboBox()
        self.box.setAccessibleName(s.label)
        if s.optional:
            self.box.addItem(MODEL_VALUE, UNSET)
        for v in s.enum:
            self.box.addItem(v, v)
        self._lay.addWidget(self.box)
        self.box.activated.connect(lambda i: self.edited.emit(self.box.itemData(i)))

    def show(self, value):
        self.box.blockSignals(True)
        i = self.box.findData(UNSET if value is None else value)
        self.box.setCurrentIndex(max(i, 0))
        self.box.blockSignals(False)


class NumberEditor(Editor):
    """Spin box for numbers with a known range; optional ones get an 'auto' position."""

    def __init__(self, s, parent=None):
        super().__init__(s, parent)
        r = s.range or {}
        self.integer = s.type == "int"
        step = r.get("step") or (1 if self.integer else 0.1)
        lo, hi = r.get("min", -1e9), r.get("max", 1e9)
        self.box = QSpinBox() if self.integer else QDoubleSpinBox()
        if not self.integer:
            self.box.setDecimals(3)
        self.sentinel = None
        if s.optional:  # one step below the minimum means "unset"
            self.sentinel = lo - step
            lo = self.sentinel
            self.box.setSpecialValueText("auto")
        self.box.setRange(int(lo) if self.integer else lo, int(hi) if self.integer else hi)
        self.box.setSingleStep(int(step) if self.integer else step)
        self.box.setKeyboardTracking(False)
        self.box.setAccessibleName(s.label)
        self.box.setMinimumWidth(90)
        self._lay.addWidget(self.box)
        self.box.valueChanged.connect(self._changed)

    def _changed(self, v):
        if self.sentinel is not None and v <= self.sentinel + 1e-12:
            self.edited.emit(UNSET)
        else:
            self.edited.emit(int(v) if self.integer else float(v))

    def show(self, value):
        self.box.blockSignals(True)
        if value is None:
            self.box.setValue(self.box.minimum())
        else:
            self.box.setValue(value)
        self.box.blockSignals(False)


class ColorEditor(Editor):
    def __init__(self, s, parent=None):
        super().__init__(s, parent)
        self.btn = QPushButton()
        self.btn.setMinimumWidth(110)
        self.btn.setAccessibleName(s.label)
        self.btn.clicked.connect(self._pick)
        self._lay.addWidget(self.btn)
        self.value = None

    def _pick(self):
        start = QColor.fromRgbF(*self.value) if self.value else QColor(128, 128, 128)
        c = QColorDialog.getColor(start, self.window(), self.setting.label)
        if c.isValid():
            self.edited.emit([c.redF(), c.greenF(), c.blueF()])

    def show(self, value):
        self.value = list(value) if value is not None else None
        if value is None:
            self.btn.setText("model's colour")
            self.btn.setStyleSheet("")
            return
        c = QColor.fromRgbF(*[min(max(v, 0.0), 1.0) for v in value])
        fg = "black" if c.lightnessF() > 0.55 else "white"
        self.btn.setText(format_value("color", value))
        self.btn.setStyleSheet(f"background-color: {c.name()}; color: {fg};")


class DirectionEditor(Editor):
    def __init__(self, s, parent=None):
        super().__init__(s, parent)
        self.box = QComboBox()
        self.box.setEditable(True)
        self.box.addItems(DIRECTIONS)
        self.box.setToolTip("±X, ±Y, ±Z, combinations like -Y+Z, or three numbers x,y,z")
        self.box.setAccessibleName(s.label)
        self._lay.addWidget(self.box)
        self.box.activated.connect(lambda i: self.edited.emit(Text(self.box.itemText(i))))
        self.box.lineEdit().editingFinished.connect(
            lambda: self.edited.emit(Text(self.box.currentText().strip())))

    def show(self, value):
        self.box.blockSignals(True)
        self.box.setEditText("" if value is None else
                             value if isinstance(value, str) else fmt_direction(value))
        self.box.blockSignals(False)


class TextEditor(Editor):
    """Free text: paths, strings, vectors, colormaps, transforms. Applied on Enter/leave."""
    wide = True

    def __init__(self, s, parent=None, browse: str | None = None, choices=()):
        super().__init__(s, parent)
        if choices or s.key == "model.scivis.array_name":
            self.combo = QComboBox()
            self.combo.setEditable(True)
            self.combo.addItems(list(choices))
            self.edit = self.combo.lineEdit()
            self.combo.activated.connect(lambda i: self._emit())
            self._lay.addWidget(self.combo, 1)
        else:
            self.combo = None
            self.edit = QLineEdit()
            self._lay.addWidget(self.edit, 1)
        self.edit.setAccessibleName(s.label)
        if s.optional or s.default in (None, ""):
            self.edit.setPlaceholderText("not set" if s.libf3d else "")
        if s.type in ("int",):
            self.edit.setValidator(QIntValidator())
        elif s.type in ("double", "ratio") and not s.range:
            self.edit.setValidator(QDoubleValidator())
        self.edit.editingFinished.connect(self._emit)
        if browse:
            b = QToolButton()
            b.setText("…")
            b.setToolTip("Browse")
            b.clicked.connect(lambda: self._browse(browse))
            self._lay.addWidget(b)
        self._shown = None

    def set_choices(self, choices):
        if self.combo is not None:
            cur = self.edit.text()
            self.combo.blockSignals(True)
            self.combo.clear()
            self.combo.addItems(list(choices))
            self.edit.setText(cur)
            self.combo.blockSignals(False)

    def _browse(self, mode):
        if mode == "save":
            path, _ = QFileDialog.getSaveFileName(self.window(), self.setting.label)
        elif mode == "dir":
            path = QFileDialog.getExistingDirectory(self.window(), self.setting.label)
        else:
            path, _ = QFileDialog.getOpenFileName(self.window(), self.setting.label)
        if path:
            self.edit.setText(path)
            self._emit()

    def _emit(self):
        text = self.edit.text().strip()
        if text == self._shown:
            return
        self._shown = text
        self.edited.emit(UNSET if text == "" else Text(text))

    def show(self, value):
        text = "" if value is None else (value if isinstance(value, str)
                                         else format_value(self.setting.type, value))
        self._shown = text
        self.edit.blockSignals(True)
        self.edit.setText(text)
        self.edit.blockSignals(False)


class ActionEditor(Editor):
    """For CLI options that are actions (--list-readers …): a button."""

    def __init__(self, s, parent=None, text="Show"):
        super().__init__(s, parent)
        self.btn = QPushButton(text)
        self.btn.setAccessibleName(s.label)
        self.btn.clicked.connect(lambda: self.edited.emit(True))
        self._lay.addWidget(self.btn)

    def show(self, value):
        pass


PATH_BROWSE = {"path": "open", "script": "open"}
CLI_BROWSE = {"--output": "save", "--output-video": "save", "--save-statefile": "save",
              "--statefile-filename": "save", "--screenshot-filename": "save",
              "--plugins-path": "dir", "--config": "open", "--load-statefile": "open",
              "--colormap-file": "open", "--volume-opacity-file": "open",
              "--reference": "open", "--interaction-test-record": "save",
              "--interaction-test-play": "open", "--command-script": "open"}


def make_editor(s: Setting, action: bool = False) -> Editor:
    if action:
        return ActionEditor(s, text="Open…" if s.key == "--input" else "Show")
    t = s.type.lower()
    if t == "bool":
        return BoolEditor(s)
    if s.enum:
        return EnumEditor(s)
    if t in ("int", "double", "ratio") and (s.range or not s.optional):
        return NumberEditor(s)  # optional numbers without a range keep a "not set" box
    if t == "color":
        return ColorEditor(s)
    if t == "direction":
        return DirectionEditor(s)
    if s.key == "scene.force_reader":
        from .engine import reader_names
        return TextEditor(s, choices=reader_names())
    browse = PATH_BROWSE.get(t) or CLI_BROWSE.get(s.key)
    return TextEditor(s, browse=browse)
