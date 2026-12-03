# SPDX-License-Identifier: GPL-3.0-or-later
"""3dOpenView main window (M1 shell: menus, viewport, settings browser, level selector)."""
from __future__ import annotations

import argparse
import html
import shlex
import sys
from pathlib import Path

import f3d
from PySide6.QtCore import QSettings, QSize, Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QGuiApplication, QKeySequence
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QDialogButtonBox,
                               QDockWidget, QFileDialog, QFrame, QGroupBox, QHBoxLayout,
                               QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
                               QMessageBox, QPushButton, QScrollArea,
                               QStackedWidget, QTextBrowser, QToolBar, QToolButton,
                               QVBoxLayout, QWidget)

from . import __version__, catalogue
from . import engine as eng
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

class SettingRow(QFrame):
    def __init__(self, s: catalogue.Setting, parent=None):
        super().__init__(parent)
        self.setting = s
        self.setObjectName("settingRow")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(4, 3, 4, 3)
        text = QVBoxLayout()
        title = QLabel(f"<b>{html.escape(s.label)}</b>")
        tip = QLabel(html.escape(s.tip))
        tip.setWordWrap(True)
        tip.setStyleSheet("color: palette(placeholder-text);")
        text.addWidget(title)
        text.addWidget(tip)
        if s.cli_flag:
            flag = QLabel(f"<code>{html.escape(s.cli_flag)}</code>")
            flag.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            flag.setStyleSheet("color: palette(placeholder-text); font-size: small;")
            text.addWidget(flag)
        lay.addLayout(text, 1)
        btn = QToolButton()
        btn.setText("?")
        btn.setToolTip(f"Help on {s.label}")
        btn.setAccessibleName(f"Help on {s.label}")
        btn.clicked.connect(lambda: HelpDialog(s, self.window()).exec())
        lay.addWidget(btn, 0, Qt.AlignmentFlag.AlignTop)
        self.setToolTip(s.tip)


class SettingsBrowser(QWidget):
    """Panel list on the left, the chosen panel's settings (grouped) on the right."""

    def __init__(self, parent=None):
        super().__init__(parent)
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
        self.rebuild()

    def set_level(self, level: str):
        self.level = level
        self.rebuild()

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
                    row = SettingRow(s)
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


# --- command bar -------------------------------------------------------------------------

class CommandBar(QWidget):
    """Shows the f3d command equivalent to the current state (SPEC F-4; editable at M3)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 2, 6, 2)
        lay.addWidget(QLabel("Command:"))
        self.edit = QLineEdit()
        self.edit.setReadOnly(True)
        self.edit.setFont(QGuiApplication.font())
        self.edit.setStyleSheet("font-family: monospace;")
        lay.addWidget(self.edit, 1)
        copy = QPushButton("Copy")
        copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.edit.text()))
        lay.addWidget(copy)

    def show_state(self, up: str, path: str | None):
        args = ["f3d", f"--up={up}"]
        if path:
            args.append(path)
        self.edit.setText(shlex.join(args))


# --- main window -------------------------------------------------------------------------

class MainWindow(QMainWindow):
    levelChanged = Signal(str)

    def __init__(self, settings: QSettings | None = None):
        super().__init__()
        self.prefs = settings or QSettings(ORG, APP)
        self.setWindowTitle("3dOpenView")
        self.setAcceptDrops(True)

        self.viewport = F3DViewport()
        self.viewport.fileLoaded.connect(self._on_loaded)
        self.viewport.loadFailed.connect(self._on_load_failed)
        self.viewport.engineFailed.connect(self._on_engine_failed)
        self.viewport.engineReady.connect(self._on_engine_ready)
        central = QWidget()
        cl = QVBoxLayout(central)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)
        cl.addWidget(self.viewport, 1)
        self.command_bar = CommandBar()
        cl.addWidget(self.command_bar)
        self.setCentralWidget(central)

        self.browser = SettingsBrowser()
        self.dock = QDockWidget("Settings", self)
        self.dock.setObjectName("settingsDock")
        self.dock.setWidget(self.browser)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.dock)

        self._build_toolbar()
        self._build_menus()
        self.statusBar().showMessage(f"F3D {f3d.__version__}")

        self.set_level(self.prefs.value("level", "basic"))
        self._refresh_command()
        geo = self.prefs.value("geometry")
        if geo is not None:
            self.restoreGeometry(geo)
        else:
            self.resize(1280, 800)
            self.resizeDocks([self.dock], [500], Qt.Orientation.Horizontal)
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
        self.up_box.currentIndexChanged.connect(self._on_up_changed)
        tb.addWidget(self.up_box)
        tb.addSeparator()
        self.act_reset = QAction("Reset view", self)
        self.act_reset.setShortcut("Ctrl+R")
        self.act_reset.triggered.connect(self.viewport.reset_camera)
        tb.addAction(self.act_reset)

    def _build_menus(self):
        mb = self.menuBar()
        m_file = mb.addMenu("&File")
        m_file.addAction(self.act_open)
        self.m_recent = m_file.addMenu("Open &Recent")
        self._rebuild_recent()
        m_file.addSeparator()
        act_quit = QAction("&Quit", self)
        act_quit.setShortcut(QKeySequence.StandardKey.Quit)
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
        m_view.addAction(self.dock.toggleViewAction())

        m_help = mb.addMenu("&Help")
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
    def open_dialog(self):
        start = self.prefs.value("lastDir", str(Path.home()))
        path, _ = QFileDialog.getOpenFileName(self, "Open a 3D model", start, MODEL_FILTER)
        if path:
            self.open_file(path)

    def open_file(self, path: str):
        path = str(Path(path).expanduser())
        if not Path(path).exists():
            QMessageBox.warning(self, "Open", f"The file does not exist:\n{path}")
            return
        self.prefs.setValue("lastDir", str(Path(path).parent))
        self.statusBar().showMessage(f"Opening {Path(path).name}…")
        self.viewport.load(path)
        self._sync_up_box()
        self._refresh_command()

    def _on_loaded(self, path: str):
        self.setWindowTitle(f"{Path(path).name} — 3dOpenView")
        self.statusBar().showMessage(f"Opened {path}", 5000)
        recent = [p for p in self._recent() if p != path]
        self.prefs.setValue("recent", [path] + recent[: MAX_RECENT - 1])
        self._rebuild_recent()
        self._refresh_command()

    def _on_load_failed(self, path: str, msg: str):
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

    # --- up / command --------------------------------------------------------------------
    def _sync_up_box(self):
        self.up_box.blockSignals(True)
        self.up_box.setCurrentIndex(self.up_box.findData(self.viewport.up))
        self.up_box.blockSignals(False)

    def _on_up_changed(self, i: int):
        self.viewport.set_up(self.up_box.itemData(i))
        self._refresh_command()
        self.viewport.setFocus()

    def _refresh_command(self):
        self.command_bar.show_state(self.viewport.up, self.viewport.current_file
                                    or self.viewport._pending)

    # --- misc ----------------------------------------------------------------------------
    def about(self):
        QMessageBox.about(
            self, "About 3dOpenView",
            f"<h3>3dOpenView {__version__}</h3>"
            "<p>A graphical front end for the F3D 3D viewer.</p>"
            f"<p>F3D {f3d.__version__} · Qt {QGuiApplication.instance().applicationVersion() or ''}</p>"
            "<p>© 2026 Rajiv Tyagi, T&amp;C Technology. Licensed under the GNU GPL v3 or "
            "later.</p>")

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        urls = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if urls:
            self.open_file(urls[0])

    def closeEvent(self, e):
        self.prefs.setValue("geometry", self.saveGeometry())
        self.prefs.setValue("windowState", self.saveState())
        super().closeEvent(e)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="3dopenview",
                                 description="A graphical front end for the F3D viewer.")
    ap.add_argument("file", nargs="?", help="model file to open")
    ap.add_argument("--level", choices=catalogue.LEVELS, help="settings level to start at")
    ap.add_argument("--version", action="store_true", help="print versions and exit")
    args = ap.parse_args(argv)
    if args.version:
        print(f"3dOpenView {__version__} (F3D {f3d.__version__}, "
              f"Python {sys.version.split()[0]})")
        return 0
    set_default_surface_format()
    app = QApplication(sys.argv[:1])
    app.setOrganizationName(ORG)
    app.setApplicationName(APP)
    app.setApplicationVersion(__version__)
    win = MainWindow()
    if args.level:
        win.set_level(args.level)
    win.show()
    if args.file:
        win.open_file(args.file)
    return app.exec()
