# SPDX-License-Identifier: GPL-3.0-or-later
"""3dOpenView main window: viewport, live settings panels, command bar, info and log."""
from __future__ import annotations

import argparse
import html
import shlex
import sys
from pathlib import Path

import f3d
from PySide6.QtCore import QSettings, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup, QFont, QGuiApplication, QKeySequence
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDialogButtonBox,
                               QDockWidget, QFileDialog, QFrame, QGroupBox, QHBoxLayout,
                               QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
                               QMessageBox, QPlainTextEdit, QPushButton, QScrollArea,
                               QStackedWidget, QTextBrowser, QToolBar, QToolButton,
                               QVBoxLayout, QWidget)

from . import __version__, catalogue, files, modelinfo
from . import engine as eng
from .controller import COMMAND_ONLY_WHERE, Controller, setting_mode
from .controls import Text, TextEditor, make_editor
from .viewport import F3DViewport, set_default_surface_format

ORG, APP = "T&C Technology", "3dOpenView"
MAX_RECENT = 10

UP_CHOICES = (("Z up (CAD, 3D printing)", "+Z"), ("Y up (glTF, games)", "+Y"),
              ("X up", "+X"), ("−Z up", "-Z"), ("−Y up", "-Y"), ("−X up", "-X"))

MODEL_FILTER = ("3D models (*.stl *.step *.stp *.iges *.igs *.obj *.ply *.3mf *.gltf *.glb "
                "*.fbx *.dae *.off *.3ds *.wrl *.x3d *.usd *.usda *.usdc *.usdz *.vtk *.vtp "
                "*.vtu *.vti *.vtr *.vts *.vtm *.pts *.las *.laz *.splat *.spz *.abc *.ifc "
                "*.drc *.mhd *.nrrd *.nii *.dcm *.tif *.tiff *.exr *.hdr);;All files (*)")


# --- help dialog -------------------------------------------------------------------------

def md_to_html(text: str) -> str:
    """The small Markdown subset used in our help and F3D's reference text: paragraphs,
    '- ' bullet lists, `code`, _emphasis_ and [links](…) shown as plain text."""
    import re

    def inline(s: str) -> str:
        s = html.escape(s)
        s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"(?<![\w])_([^_]+)_(?![\w])", r"<i>\1</i>", s)
        return s

    out = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if lines and all(ln.startswith("- ") for ln in lines):
            out.append("<ul>" + "".join(f"<li>{inline(ln[2:])}</li>" for ln in lines) + "</ul>")
        elif lines:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "".join(out)


def setting_help_html(s: catalogue.Setting) -> str:
    e = html.escape
    rows = []
    if s.cli:
        rows.append(("Command line", " ".join(f"<code>{e(c)}</code>" for c in s.cli)))
    if s.libf3d:
        rows.append(("Engine option", f"<code>{e(s.libf3d)}</code>"))
        rows.append(("Set by name", f"<code>-D {e(s.libf3d)}=…</code>"))
    if s.type:
        rows.append(("Type", e(s.type)))
    if s.enum:
        rows.append(("Choices", ", ".join(f"<code>{e(v)}</code>" for v in s.enum)))
    if s.range:
        r = s.range
        rows.append(("Range", f"{r['min']:g} to {r['max']:g} (step {r['step']:g})"))
    if s.default not in (None, ""):
        rows.append(("Default", f"<code>{e(str(s.default))}</code>"))
    elif s.optional:
        rows.append(("Default", "not set — the model's own value is used"))
    if s.on_load:
        rows.append(("When", "takes effect when a file is (re)loaded"))
    rows.append(("Level", catalogue.LEVEL_LABELS[s.level]))
    table = "".join(f"<tr><td><b>{k}</b>&nbsp;&nbsp;</td><td>{v}</td></tr>" for k, v in rows)
    body = md_to_html(s.help or s.tip)
    ref = ""
    if s.reference:
        ref = ("<hr><p><b>F3D reference</b></p>" + md_to_html(s.reference)
               + "<p><small>From the F3D documentation (BSD-3-Clause), "
               f"F3D {e(catalogue.f3d_facts()['f3d_version'])}.</small></p>")
    return f"<h3>{e(s.label)}</h3>{body}<table>{table}</table>{ref}"


class HelpDialog(QDialog):
    def __init__(self, s: catalogue.Setting, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Help — {s.label}")
        lay = QVBoxLayout(self)
        tb = QTextBrowser()
        tb.setHtml(setting_help_html(s))
        tb.setOpenExternalLinks(True)
        lay.addWidget(tb)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.resize(560, 460)


# --- settings browser --------------------------------------------------------------------

MODE_BADGE = {
    "live": ("live", "Acts immediately in 3dOpenView and is part of the f3d command."),
    "action": ("", ""),
}


class SettingRow(QFrame):
    """One setting: label, editor, reset, help; tip and CLI flag underneath."""

    def __init__(self, s: catalogue.Setting, ctl: Controller, parent=None):
        super().__init__(parent)
        self.setting, self.ctl = s, ctl
        self.mode = setting_mode(s)
        self.setObjectName("settingRow")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(4, 3, 4, 3)
        outer.setSpacing(1)
        top = QHBoxLayout()
        self.title = QLabel(f"<b>{html.escape(s.label)}</b>")
        self.title.setWordWrap(True)   # long names wrap instead of widening the panel
        top.addWidget(self.title, 1)
        if self.mode == "special":
            self.editor = QLabel("<i>for pasted commands</i>")
            self.editor.wide = False
        else:
            self.editor = make_editor(s, action=self.mode == "action")
            self.editor.edited.connect(lambda v: ctl.apply(s.key, v))
        if not self.editor.wide:
            top.addWidget(self.editor)
        self.reset_btn = QToolButton()
        self.reset_btn.setText("↺")
        self.reset_btn.setToolTip("Back to the default")
        self.reset_btn.setAccessibleName(f"Reset {s.label}")
        self.reset_btn.clicked.connect(lambda: ctl.reset(s.key))
        if self.mode not in ("action", "special"):
            top.addWidget(self.reset_btn)
        btn = QToolButton()
        btn.setText("?")
        btn.setToolTip(f"Help on {s.label}")
        btn.setAccessibleName(f"Help on {s.label}")
        btn.clicked.connect(lambda: HelpDialog(s, self.window()).exec())
        top.addWidget(btn)
        outer.addLayout(top)
        tip = QLabel(s.tip)
        tip.setTextFormat(Qt.TextFormat.PlainText)
        tip.setWordWrap(True)
        tip.setStyleSheet("color: palette(placeholder-text);")
        outer.addWidget(tip)
        if self.editor.wide:
            outer.addWidget(self.editor)
        foot = []
        if s.cli_flag:
            foot.append(f"<code>{html.escape(s.cli_flag)}</code>")
        elif s.libf3d:
            foot.append(f"<code>-D {html.escape(s.libf3d)}</code>")
        if self.mode == "special":
            foot.append("<i>understood in pasted commands and settings files</i>")
        elif self.mode == "command":
            where = COMMAND_ONLY_WHERE.get(s.key, "f3d command")
            foot.append(f"<i>command only — used by {html.escape(where)}</i>")
        elif self.mode == "live":
            foot.append("<i>live</i>")
        if s.on_load:
            foot.append("<i>reloads the file</i>")
        self.missing = eng.missing_module(s.key)
        if self.missing:
            foot.append(f"<i>not available: this F3D build has no {self.missing} module</i>")
        flag = QLabel(" · ".join(foot))
        flag.setWordWrap(True)
        flag.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        flag.setStyleSheet("color: palette(placeholder-text); font-size: small;")
        outer.addWidget(flag)
        self.setToolTip(s.tip)
        self.refresh()

    def refresh(self):
        s = self.setting
        if self.mode not in ("action", "special"):
            self.editor.show(self.ctl.value(s))
            changed = self.ctl.is_changed(s)
            self.reset_btn.setEnabled(changed)
            self.title.setText(f"<b>{html.escape(s.label)}</b>" + (" •" if changed else ""))
        if s.key == "model.scivis.array_name" and isinstance(self.editor, TextEditor):
            info = self.ctl.vp.info
            self.editor.set_choices(info.array_names() if info else [])
        enabled = (self.ctl.engine is not None or not s.libf3d) and not self.missing
        self.editor.setEnabled(enabled)


class SettingsBrowser(QWidget):
    """Panel list on the left, the chosen panel's settings (grouped) on the right."""

    def __init__(self, ctl: Controller, parent=None):
        super().__init__(parent)
        self.ctl = ctl
        self.level = "basic"
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Find a setting…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.rebuild)
        lay.addWidget(self.search)
        body = QHBoxLayout()
        body.setSpacing(4)
        self.nav = QListWidget()
        self.nav.setFixedWidth(165)
        self.pages = QStackedWidget()
        body.addWidget(self.nav)
        body.addWidget(self.pages, 1)
        lay.addLayout(body, 1)
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.rows: list[SettingRow] = []
        ctl.changed.connect(self.refresh_values)
        self.rebuild()

    def set_level(self, level: str):
        self.level = level
        self.rebuild()

    def refresh_values(self):
        for r in self.rows:
            r.refresh()

    def row(self, key: str) -> SettingRow | None:
        return next((r for r in self.rows if r.setting.key == key), None)

    def rebuild(self, *_):
        current = self.nav.currentRow()
        needle = self.search.text().strip().lower()
        self.nav.clear()
        while self.pages.count():
            w = self.pages.widget(0)
            self.pages.removeWidget(w)
            w.deleteLater()
        self.rows = []
        for panel, groups in catalogue.by_panel(self.level).items():
            page = QWidget()
            pl = QVBoxLayout(page)
            n = 0
            for group, items in groups.items():
                items = [s for s in items if not needle or needle in
                         f"{s.label} {s.tip} {s.key} {' '.join(s.cli)}".lower()]
                if not items:
                    continue
                box = QGroupBox(group.replace("&", "&&"))  # '&' would be a mnemonic
                bl = QVBoxLayout(box)
                bl.setSpacing(0)
                for s in items:
                    row = SettingRow(s, self.ctl)
                    bl.addWidget(row)
                    self.rows.append(row)
                pl.addWidget(box)
                n += len(items)
            if n == 0:
                empty = QLabel("Nothing here at this level." if not needle else "No match.")
                empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
                pl.addWidget(empty)
            pl.addStretch(1)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setWidget(page)
            self.pages.addWidget(scroll)
            item = QListWidgetItem(f"{catalogue.PANELS[panel]}  ({n})")
            item.setData(Qt.ItemDataRole.UserRole, panel)
            self.nav.addItem(item)
        self.nav.setCurrentRow(max(current, 0))


# --- command bar, info, log ----------------------------------------------------------------

class CommandBar(QWidget):
    """The f3d command for the current state (SPEC F-4), both ways: it follows every change,
    and a command typed or pasted into it is loaded with Enter. Esc puts back the current
    state's command."""

    applyRequested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 2, 6, 2)
        lay.addWidget(QLabel("Command:"))
        self.edit = QLineEdit()
        self.edit.setFont(QFont("monospace"))
        self.edit.setToolTip("The f3d command for this view. Edit it or paste one, then "
                             "press Enter to load it; Esc goes back.")
        self.edit.setAccessibleName("f3d command")
        lay.addWidget(self.edit, 1)
        self.apply_btn = QPushButton("Apply")
        self.apply_btn.setToolTip("Load the edited command (Enter)")
        self.revert_btn = QPushButton("Revert")
        self.revert_btn.setToolTip("Back to the command for the current view (Esc)")
        copy = QPushButton("Copy")
        copy.setToolTip("Copy the command, to run the same view with the f3d program")
        for b in (self.apply_btn, self.revert_btn, copy):
            lay.addWidget(b)
        copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.edit.text()))
        self.apply_btn.clicked.connect(self._apply)
        self.revert_btn.clicked.connect(self.revert)
        self.edit.returnPressed.connect(self._apply)
        self.edit.textEdited.connect(lambda _t: self._set_dirty(True))
        esc = QAction(self.edit)
        esc.setShortcut(QKeySequence(Qt.Key.Key_Escape))
        esc.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        esc.triggered.connect(self.revert)
        self.edit.addAction(esc)
        self.current = ""
        self.dirty = False
        self._set_dirty(False)

    def _set_dirty(self, dirty: bool):
        self.dirty = dirty
        self.apply_btn.setVisible(dirty)
        self.revert_btn.setVisible(dirty)
        self.edit.setStyleSheet("QLineEdit { border: 1px solid palette(highlight); }"
                                if dirty else "")

    def set_command(self, text: str):
        """Show the current state's command, unless the user is editing one."""
        self.current = text
        if not self.dirty:
            self.edit.setText(text)
            self.edit.setCursorPosition(0)

    def revert(self):
        self._set_dirty(False)
        self.set_command(self.current)

    def _apply(self):
        if self.dirty:
            self.applyRequested.emit(self.edit.text())


class InfoPane(QTextBrowser):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHtml(modelinfo.info_html(None))

    def show_info(self, info):
        self.setHtml(modelinfo.info_html(info))


class LogPane(QWidget):
    LEVELS = ("debug", "info", "warning", "error", "quiet")

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(2, 2, 2, 2)
        top = QHBoxLayout()
        top.addWidget(QLabel("Show:"))
        self.level_box = QComboBox()
        for lv in self.LEVELS:
            self.level_box.addItem(lv, lv)
        self.level_box.setCurrentIndex(1)
        self.level_box.setToolTip("Log detail (--verbose)")
        top.addWidget(self.level_box)
        top.addStretch(1)
        clear = QPushButton("Clear")
        top.addWidget(clear)
        lay.addLayout(top)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setMaximumBlockCount(5000)
        self.text.setFont(QFont("monospace"))
        self.text.setPlaceholderText(
            "F3D reports little at the 'info' level when a file opens normally. Choose "
            "'debug' to see everything it reports (readers, data arrays, camera).")
        lay.addWidget(self.text, 1)
        clear.clicked.connect(self.text.clear)
        modelinfo.LogHub.get().line.connect(self.add)

    @property
    def threshold(self) -> str:
        return self.level_box.currentData()

    def set_threshold(self, level: str):
        i = self.level_box.findData(level)
        if i >= 0:
            self.level_box.setCurrentIndex(i)

    def add(self, level: str, msg: str):
        if not modelinfo.level_passes(level, self.threshold):
            return
        tag = {"DEBUG": "debug", "INFO": "info", "WARN": "WARNING", "ERROR": "ERROR"}.get(level, level)
        for ln in msg.splitlines() or [""]:
            self.text.appendPlainText(f"[{tag}] {ln}" if ln.strip() else "")


class InfoDialog(QDialog):
    def __init__(self, title: str, body: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        lay = QVBoxLayout(self)
        tb = QTextBrowser()
        tb.setHtml(body)
        lay.addWidget(tb)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.resize(720, 520)


# --- main window -------------------------------------------------------------------------

class MainWindow(QMainWindow):
    levelChanged = Signal(str)

    def __init__(self, settings: QSettings | None = None):
        super().__init__()
        self.prefs = settings or QSettings(ORG, APP)
        self.setWindowTitle("3dOpenView")
        self.setAcceptDrops(True)
        self.groups: list[list[str]] = []
        self.group_index = 0
        self.forced_up: str | None = None  # an Up given by a loaded command

        self.viewport = F3DViewport()
        self.ctl = Controller(self.viewport, self)
        self.viewport.fileLoaded.connect(self._on_loaded)
        self.viewport.loadFailed.connect(self._on_load_failed)
        self.viewport.engineFailed.connect(self._on_engine_failed)
        self.viewport.engineReady.connect(self._on_engine_ready)
        self.viewport.infoReady.connect(self._on_info)
        self.ctl.changed.connect(self._on_state_changed)
        self.ctl.message.connect(lambda m: self.statusBar().showMessage(m, 5000))
        self.ctl.error.connect(lambda t, m: QMessageBox.warning(self, t, m))
        self.ctl.infoRequested.connect(lambda t, b: InfoDialog(t, b, self).exec())
        self.ctl.openRequested.connect(self.open_dialog)

        central = QWidget()
        cl = QVBoxLayout(central)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)
        from .help_ui import WelcomeOverlay, welcome_container
        self.welcome = WelcomeOverlay()
        self.welcome.openFile.connect(lambda: self.open_dialog())
        self.welcome.openFolder.connect(lambda: self.open_folder_dialog())
        self.welcome.openSample.connect(self.open_sample)
        self.welcome.openRecent.connect(self.open_file)
        self.welcome.closed.connect(lambda: self.show_welcome(False))
        cl.addWidget(welcome_container(self.viewport, self.welcome), 1)
        self.command_bar = CommandBar()
        self.command_bar.applyRequested.connect(self.apply_command)
        cl.addWidget(self.command_bar)
        self.setCentralWidget(central)

        self.browser = SettingsBrowser(self.ctl)
        self.dock = QDockWidget("Settings", self)
        self.dock.setObjectName("settingsDock")
        self.dock.setWidget(self.browser)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.dock)

        self.info_pane = InfoPane()
        self.info_dock = QDockWidget("Model information", self)
        self.info_dock.setObjectName("infoDock")
        self.info_dock.setWidget(self.info_pane)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.info_dock)
        self.log_pane = LogPane()
        self.log_dock = QDockWidget("F3D log", self)
        self.log_dock.setObjectName("logDock")
        self.log_dock.setWidget(self.log_pane)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.log_dock)
        self.tabifyDockWidget(self.info_dock, self.log_dock)
        self.info_dock.raise_()
        self.log_pane.level_box.currentIndexChanged.connect(self._on_log_level_box)
        self.ctl.logLevelChanged.connect(self.log_pane.set_threshold)

        self._build_toolbar()
        self._build_menus()
        self.statusBar().showMessage(f"F3D {f3d.__version__}")

        self.set_level(self.prefs.value("level", "basic"))
        self._on_state_changed()
        geo = self.prefs.value("geometry")
        if geo is not None:
            self.restoreGeometry(geo)
        else:
            self.resize(1400, 860)
            self.resizeDocks([self.dock, self.info_dock], [500, 300], Qt.Orientation.Horizontal)
        state = self.prefs.value("windowState")
        if state is not None:
            self.restoreState(state)

    # --- construction --------------------------------------------------------------------
    def _build_toolbar(self):
        tb = QToolBar("Main")
        tb.setObjectName("mainToolbar")
        tb.setIconSize(QSize(18, 18))
        self.addToolBar(tb)
        self.act_open = QAction("Open…", self)
        self.act_open.setShortcut(QKeySequence.StandardKey.Open)
        self.act_open.triggered.connect(self.open_dialog)
        tb.addAction(self.act_open)
        self.act_prev = QAction("◀ Previous", self)
        self.act_prev.setShortcut("PgUp")
        self.act_prev.setToolTip("Previous file or group (Page Up)")
        self.act_prev.triggered.connect(lambda: self.step_group(-1))
        self.act_next = QAction("Next ▶", self)
        self.act_next.setShortcut("PgDown")
        self.act_next.setToolTip("Next file or group (Page Down)")
        self.act_next.triggered.connect(lambda: self.step_group(+1))
        tb.addAction(self.act_prev)
        tb.addAction(self.act_next)
        tb.addSeparator()
        tb.addWidget(QLabel(" Level: "))
        self.level_box = QComboBox()
        for lv in catalogue.LEVELS:
            self.level_box.addItem(catalogue.LEVEL_LABELS[lv], lv)
        self.level_box.setToolTip("How many settings to show: Basic, Standard or Expert")
        self.level_box.currentIndexChanged.connect(
            lambda i: self.set_level(self.level_box.itemData(i)))
        tb.addWidget(self.level_box)
        tb.addSeparator()
        tb.addWidget(QLabel(" Up: "))
        self.up_box = QComboBox()
        for label, value in UP_CHOICES:
            self.up_box.addItem(label, value)
        self.up_box.setToolTip("Which axis points up (see Help on 'Up direction')")
        self.up_box.activated.connect(self._on_up_box)
        tb.addWidget(self.up_box)
        tb.addSeparator()
        self.act_reset = QAction("Reset view", self)
        self.act_reset.setShortcut("Ctrl+R")
        self.act_reset.triggered.connect(self.ctl.reset_view)
        tb.addAction(self.act_reset)
        self._update_group_actions()

    def _build_menus(self):
        mb = self.menuBar()
        m_file = mb.addMenu("&File")
        m_file.addAction(self.act_open)
        act_folder = QAction("Open &Folder…", self)
        act_folder.triggered.connect(self.open_folder_dialog)
        m_file.addAction(act_folder)
        self.m_recent = m_file.addMenu("Open &Recent")
        self._rebuild_recent()
        m_file.addSeparator()
        m_file.addAction(self.act_prev)
        m_file.addAction(self.act_next)
        act_reload = QAction("Re&load", self)
        act_reload.setShortcut("F5")
        act_reload.triggered.connect(self.viewport.reload)
        m_file.addAction(act_reload)
        m_file.addSeparator()
        act_img = QAction("Save &Image…", self)
        act_img.setShortcut("Ctrl+E")
        act_img.triggered.connect(self.save_image_dialog)
        m_file.addAction(act_img)
        act_batch = QAction("&Batch Render…", self)
        act_batch.setShortcut("Ctrl+B")
        act_batch.triggered.connect(self.batch_dialog)
        m_file.addAction(act_batch)
        m_file.addSeparator()
        act_quit = QAction("&Quit", self)
        act_quit.setShortcut("Ctrl+Q")   # the standard Quit key is empty on Windows
        act_quit.triggered.connect(self.close)
        m_file.addAction(act_quit)

        m_view = mb.addMenu("&View")
        m_level = m_view.addMenu("&Level")
        self.level_actions = QActionGroup(self)
        for lv in catalogue.LEVELS:
            a = QAction(catalogue.LEVEL_LABELS[lv], self, checkable=True)
            a.setData(lv)
            a.triggered.connect(lambda _=False, lv=lv: self.set_level(lv))
            self.level_actions.addAction(a)
            m_level.addAction(a)
        m_view.addAction(self.act_reset)
        from .render import VIEW_LABELS, VIEWS
        m_cam = m_view.addMenu("&Camera")
        for v in VIEWS:
            a = m_cam.addAction(VIEW_LABELS[v])
            a.triggered.connect(lambda _=False, v=v: self.ctl.set_view(v))
        m_view.addSeparator()
        m_view.addAction(self.dock.toggleViewAction())
        m_view.addAction(self.info_dock.toggleViewAction())
        m_view.addAction(self.log_dock.toggleViewAction())

        from .config_ui import add_settings_menu
        self.settings_menu = add_settings_menu(self)

        m_help = mb.addMenu("&Help")
        from .help_ui import ReportProblemDialog, ShortcutSheet, open_guide
        for text, slot, key in (("&Welcome Screen", lambda: self.show_welcome(True), None),
                                ("&User Guide", open_guide, "F1"),
                                ("&Keyboard && Mouse Shortcuts", lambda: ShortcutSheet(self).exec(),
                                 "Ctrl+/")):
            a = QAction(text, self)
            if key:
                a.setShortcut(key)
            a.triggered.connect(slot)
            m_help.addAction(a)
        m_help.addSeparator()
        for key, text in (("--list-readers", "Supported File Formats"),
                          ("--help", "F3D Command-line Options"),
                          ("--version", "F3D Version && Features")):
            a = QAction(text, self)
            a.triggered.connect(lambda _=False, k=key: self.ctl.apply(k, True))
            m_help.addAction(a)
        m_help.addSeparator()
        a = QAction("Report a &Problem…", self)
        a.triggered.connect(lambda: ReportProblemDialog(self).exec())
        m_help.addAction(a)
        a = QAction("About 3dOpenView", self)
        a.triggered.connect(self.about)
        m_help.addAction(a)
        a = QAction("About F3D", self)
        a.triggered.connect(lambda: QMessageBox.information(
            self, "About F3D",
            f"3dOpenView uses F3D {f3d.__version__}, a fast and minimalist 3D viewer "
            "(f3d.app, BSD-3-Clause). 3dOpenView is a separate project, not affiliated "
            "with F3D."))
        m_help.addAction(a)

    # --- level ---------------------------------------------------------------------------
    def set_level(self, level: str):
        if level not in catalogue.LEVELS:
            level = "basic"
        self.level = level
        self.prefs.setValue("level", level)
        self.level_box.blockSignals(True)
        self.level_box.setCurrentIndex(catalogue.LEVELS.index(level))
        self.level_box.blockSignals(False)
        for a in self.level_actions.actions() if hasattr(self, "level_actions") else []:
            a.setChecked(a.data() == level)
        self.browser.set_level(level)
        self.levelChanged.emit(level)

    # --- files ---------------------------------------------------------------------------
    # --- rendering to files (SPEC F-6, F-7) ------------------------------------------------
    def save_image_dialog(self):
        if not self.viewport.current_files:
            QMessageBox.information(self, "Save Image", "Open a model first.")
            return
        from .render_ui import SaveImageDialog
        SaveImageDialog(self).exec()

    def batch_dialog(self):
        from .render_ui import BatchDialog
        if getattr(self, "_batch", None) is None:
            self._batch = BatchDialog(self)
        if not self._batch.models() and self.viewport.current_files:
            self._batch.add_paths(list(self.viewport.current_files))
        self._batch.show()
        self._batch.raise_()

    def start_render(self, job: dict, label: str):
        from .render_ui import RenderRunner
        if getattr(self, "render_runner", None) is None:
            self.render_runner = RenderRunner(self)
            self.render_runner.finished.connect(self._render_finished)
        if self.render_runner.running:
            self.statusBar().showMessage("Still saving the previous image…", 4000)
            return
        self.statusBar().showMessage(f"{label}…")
        self.render_runner.start(job)

    def _render_finished(self, s: dict):
        if s["errors"]:
            QMessageBox.warning(self, "Save Image", "The image was not saved:\n\n"
                                + "\n".join(e for _, e in s["errors"]))
            self.statusBar().clearMessage()
        elif s["outputs"]:
            self.statusBar().showMessage(f"Saved {s['outputs'][0]}", 8000)

    def _extensions(self) -> set[str]:
        exts = set()
        for r in f3d.Engine.get_readers_info():
            exts |= {"." + x.lower().lstrip(".") for x in r.extensions}
        return exts

    def open_dialog(self):
        start = self.prefs.value("lastDir", str(Path.home()))
        paths, _ = QFileDialog.getOpenFileNames(self, "Open 3D model(s)", start, MODEL_FILTER)
        if paths:
            self.open_files(paths)

    def open_folder_dialog(self):
        start = self.prefs.value("lastDir", str(Path.home()))
        d = QFileDialog.getExistingDirectory(self, "Open a folder of models", start)
        if d:
            self.open_files([d])

    def open_file(self, path: str):
        self.open_files([path])

    def open_files(self, paths, up: str | None = None):
        """Open files/folders. `up` (from a loaded command) overrides each file's default."""
        self.forced_up = up
        paths = [str(Path(p).expanduser()) for p in paths]
        missing = [p for p in paths if not Path(p).exists()]
        if missing:
            QMessageBox.warning(self, "Open", "Not found:\n" + "\n".join(missing))
            paths = [p for p in paths if p not in missing]
        if not paths:
            return
        self.prefs.setValue("lastDir", str(Path(paths[0]).parent if Path(paths[0]).is_file()
                                           else paths[0]))
        c = self.ctl.cli
        found = files.expand(paths, self._extensions(), bool(c.get("--recursive-dir-add")))
        max_mib = c.get("--max-size")
        too_big = [f for f in found if not files.size_ok(f, max_mib)]
        found = [f for f in found if f not in too_big]
        if too_big:
            self.statusBar().showMessage(
                f"Skipped {len(too_big)} file(s) larger than {max_mib} MiB", 8000)
        if not found:
            QMessageBox.information(self, "Open", "No model files to open.")
            return
        groups = files.group(found, str(c.get("--multi-file-mode", "single")),
                             c.get("--multi-file-regex") or None)
        self.groups = [[str(f) for f in g] for g in groups]
        self.group_index = 0
        self._load_group()

    def _load_group(self):
        g = self.groups[self.group_index]
        self.show_welcome(False)
        self.statusBar().showMessage(f"Opening {Path(g[0]).name}…")
        self._busy(True)
        # Let the status text and busy cursor show before F3D blocks the window while it
        # reads the file (it loads on this thread, SPEC 5.6).
        QTimer.singleShot(30, lambda: self.viewport.load(g, up=self.forced_up))
        self._update_group_actions()
        self._on_state_changed()

    def _busy(self, on: bool):
        if on and not getattr(self, "_is_busy", False):
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            self._is_busy = True
        elif not on and getattr(self, "_is_busy", False):
            QApplication.restoreOverrideCursor()
            self._is_busy = False

    def step_group(self, delta: int):
        if len(self.groups) > 1:
            self.group_index = (self.group_index + delta) % len(self.groups)
            self._load_group()

    def _update_group_actions(self):
        many = len(self.groups) > 1
        self.act_prev.setEnabled(many)
        self.act_next.setEnabled(many)

    def _on_loaded(self, path: str):
        self._busy(False)
        n = len(self.groups)
        pos = f" ({self.group_index + 1}/{n})" if n > 1 else ""
        extra = len(self.viewport.current_files) - 1
        more = f" + {extra} more" if extra > 0 else ""
        self.setWindowTitle(f"{Path(path).name}{more}{pos} — 3dOpenView")
        self.statusBar().showMessage(f"Opened {path}{more}", 5000)
        recent = [p for p in self._recent() if p != path]
        self.prefs.setValue("recent", [path] + recent[: MAX_RECENT - 1])
        self._rebuild_recent()
        self._sync_up_box()

    def _on_info(self, info):
        self.info_pane.show_info(info)
        self.browser.refresh_values()
        if info.actors == 0:
            hint = (" — check 'Force reader'" if self.viewport.engine.options.has_value(
                "scene.force_reader") else "")
            self.statusBar().showMessage(
                f"F3D opened {Path(info.files[0]).name} but found nothing to show{hint}")
        # --remove-empty-file-groups: skip a group that shows nothing
        if (self.ctl.cli.get("--remove-empty-file-groups") and info.actors == 0
                and len(self.groups) > 1):
            del self.groups[self.group_index]
            self.group_index %= len(self.groups)
            self.statusBar().showMessage("Skipped an empty file group", 5000)
            QTimer.singleShot(0, self._load_group)

    def _on_load_failed(self, path: str, msg: str):
        self._busy(False)
        self.statusBar().showMessage(f"Could not open {Path(path).name}")
        QMessageBox.warning(self, "Could not open the file",
                            f"F3D could not read:\n{path}\n\n{msg}")

    def _on_engine_ready(self):
        info = self.viewport.gl_info
        self.statusBar().showMessage(
            f"F3D {f3d.__version__} · OpenGL {info.get('gl_version')} · {info.get('renderer')}")

    def _on_engine_failed(self, msg: str):
        QMessageBox.critical(
            self, "3D view unavailable",
            "The 3D view could not start. This usually means the graphics driver does not "
            "provide OpenGL 3.2 or newer.\n\n" + msg)

    def _recent(self) -> list[str]:
        v = self.prefs.value("recent", [])
        return [v] if isinstance(v, str) else list(v or [])

    def _rebuild_recent(self):
        self.m_recent.clear()
        items = self._recent()
        for p in items:
            a = self.m_recent.addAction(p)
            a.triggered.connect(lambda _=False, p=p: self.open_file(p))
        self.m_recent.setEnabled(bool(items))

    # --- up / command / log --------------------------------------------------------------
    def _sync_up_box(self):
        self.up_box.blockSignals(True)
        i = self.up_box.findData(self.viewport.up)
        if i < 0:
            self.up_box.setEditable(False)
        self.up_box.setCurrentIndex(i)
        self.up_box.blockSignals(False)

    def _on_up_box(self, i: int):
        self.ctl.apply("scene.up_direction", Text(self.up_box.itemData(i)))
        self.viewport.setFocus()

    def _on_state_changed(self):
        self.command_bar.set_command(self.ctl.command_line())
        self._sync_up_box()

    def apply_command(self, text: str):
        """Load the state an f3d command describes (from the command bar)."""
        from .cmdline import CommandError
        base = (str(Path(self.viewport.current_file).parent) if self.viewport.current_file
                else str(Path.cwd()))
        try:
            problems, files = self.ctl.apply_command(text, cwd=base)
        except CommandError as exc:
            QMessageBox.warning(self, "Command", str(exc))
            return
        self.command_bar.revert()
        if files:
            self.open_files(files, up=self.viewport.up)
        if problems:
            QMessageBox.warning(
                self, "Command",
                "The rest of the command was loaded, but these parts were not used:\n\n• "
                + "\n• ".join(problems))
        else:
            self.statusBar().showMessage("Command loaded", 4000)

    def _on_log_level_box(self, _i: int):
        lv = self.log_pane.threshold
        if lv == "info":
            self.ctl.cli.pop("--verbose", None)
        else:
            self.ctl.cli["--verbose"] = lv
        self.ctl.changed.emit()

    # --- misc ----------------------------------------------------------------------------
    def about(self):
        from .help_ui import about_html
        QMessageBox.about(self, "About 3dOpenView", about_html())

    # --- welcome (SPEC F-10) ---------------------------------------------------------------
    def show_welcome(self, show: bool = True):
        if show:
            self.welcome.set_recent(self._recent()[:6])
            self.welcome.set_model_open(bool(self.viewport.current_files))
            self.welcome.raise_()
        self.welcome.setVisible(show)

    def open_sample(self):
        from .help_ui import SAMPLE, SAMPLE_COMMAND
        import shlex
        self.apply_command(f"{SAMPLE_COMMAND} {shlex.quote(str(SAMPLE))}")

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        urls = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if urls:
            self.open_files(urls)

    def closeEvent(self, e):
        self.prefs.setValue("geometry", self.saveGeometry())
        self.prefs.setValue("windowState", self.saveState())
        super().closeEvent(e)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="3dopenview",
                                 description="A graphical front end for the F3D viewer.")
    ap.add_argument("files", nargs="*", help="model files or folders to open")
    ap.add_argument("--level", choices=catalogue.LEVELS, help="settings level to start at")
    ap.add_argument("--version", action="store_true", help="print versions and exit")
    ap.add_argument("--self-test", nargs="?", const="", metavar="REPORT",
                    help="check this installation works; report also written to REPORT")
    ap.add_argument("--register-viewer", action="store_true",
                    help="offer 3dOpenView for 3D files in the file manager (this user)")
    ap.add_argument("--set-default", action="store_true",
                    help="with --register-viewer: make it the default viewer (Windows: "
                         "opens Settings to confirm)")
    ap.add_argument("--unregister-viewer", action="store_true",
                    help="remove what --register-viewer added")
    ap.add_argument("--batch-worker", metavar="JOB", help=argparse.SUPPRESS)
    return ap


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.batch_worker:          # internal: render a job without any window (SPEC F-7)
        from .render import worker_main
        return worker_main(args.batch_worker)
    if args.register_viewer or args.unregister_viewer:          # SPEC F-12
        from .integration import cli
        return cli(args.register_viewer, args.set_default)
    if args.self_test is not None:                              # SPEC F-11
        from .self_test import main as self_test_main
        return self_test_main([args.self_test] if args.self_test else [])
    if args.version:
        print(f"3dOpenView {__version__} (F3D {f3d.__version__}, "
              f"Python {sys.version.split()[0]})")
        return 0
    set_default_surface_format()
    app = QApplication(sys.argv[:1])
    app.setOrganizationName(ORG)
    app.setApplicationName(APP)
    app.setApplicationVersion(__version__)
    app.setDesktopFileName("3dopenview")      # matches the desktop entry (SPEC F-12)
    from PySide6.QtGui import QIcon
    icon = QIcon()
    for n in (16, 24, 32, 48, 64, 128, 256):
        icon.addFile(str(Path(__file__).parent / "data" / "icons" / f"3dopenview-{n}.png"))
    app.setWindowIcon(icon)
    modelinfo.LogHub.get()
    win = MainWindow()
    if args.level:
        win.set_level(args.level)
    win.show()
    if args.files:
        win.open_files(args.files)
    else:
        win.show_welcome(True)
    return app.exec()
