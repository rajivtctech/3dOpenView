# SPDX-License-Identifier: GPL-3.0-or-later
"""Welcome screen, keyboard-shortcut sheet, User Guide and support details (SPEC F-10)."""
from __future__ import annotations

import html
import platform
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QAction, QDesktopServices, QFont, QGuiApplication, QKeySequence
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QFrame, QHBoxLayout,
                               QLabel, QListWidget, QListWidgetItem, QPushButton, QTextBrowser,
                               QVBoxLayout, QWidget)

from . import __version__, catalogue

REPO_URL = "https://github.com/rajivtctech/3dOpenView"
GUIDE_URL = REPO_URL + "/blob/main/docs/user-guide/USER_GUIDE.md"
ISSUES_URL = REPO_URL + "/issues"
PKG = Path(__file__).resolve().parent
SAMPLE = PKG / "data" / "sample" / "wavy_surface.vtk"
# The sample opens through the command bar, so it also shows what a command looks like.
SAMPLE_COMMAND = ("f3d --anti-aliasing=fxaa --axis --grid --up=+Z --coloring-mode=scivis "
                  "--coloring-array=temperature --coloring-scalar-bar --edges "
                  "--camera-direction=-1,1,-0.8")


def guide_target() -> QUrl:
    """The User Guide shipped with the program if there is one, else the online copy."""
    for p in (PKG / "docs" / "USER_GUIDE.html", PKG.parent / "docs" / "user-guide" / "USER_GUIDE.html"):
        if p.exists():
            return QUrl.fromLocalFile(str(p))
    return QUrl(GUIDE_URL)


def open_guide():
    QDesktopServices.openUrl(guide_target())


class WelcomeOverlay(QFrame):
    """Shown over the 3D view while nothing is open (and from Help → Welcome Screen)."""

    openFile = Signal()
    openFolder = Signal()
    openSample = Signal()
    openRecent = Signal(str)
    closed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("welcome")
        self.setAutoFillBackground(True)
        self.setStyleSheet("#welcome { background: palette(window); }"
                           "QPushButton { padding: 8px 18px; text-align: left; }")
        outer = QVBoxLayout(self)
        outer.addStretch(1)
        row = QHBoxLayout()
        row.addStretch(1)
        box = QVBoxLayout()
        title = QLabel("3dOpenView")
        f = QFont(title.font())
        f.setPointSizeF(f.pointSizeF() * 2.4)
        f.setBold(True)
        title.setFont(f)
        box.addWidget(title)
        sub = QLabel("Look at 3D models — CAD parts, 3D-print files, scans, scientific data and "
                     "game assets — with every F3D setting a click away.")
        sub.setWordWrap(True)
        sub.setMaximumWidth(560)
        box.addWidget(sub)
        box.addSpacing(16)
        self.buttons = {}
        for key, text, sig in (("file", "Open a model…    Ctrl+O", self.openFile),
                               ("folder", "Open a folder of models…", self.openFolder),
                               ("sample", "Try the sample model", self.openSample),
                               ("guide", "Read the User Guide", None),
                               ("back", "Back to the model", self.closed)):
            b = QPushButton(text)
            b.clicked.connect(open_guide if sig is None else sig.emit)
            box.addWidget(b)
            self.buttons[key] = b
        box.addSpacing(16)
        self.recent_label = QLabel("Recent files")
        box.addWidget(self.recent_label)
        self.recent = QListWidget()
        self.recent.setMaximumHeight(150)
        self.recent.setMaximumWidth(560)
        self.recent.itemActivated.connect(lambda it: self.openRecent.emit(it.data(Qt.ItemDataRole.UserRole)))
        self.recent.itemClicked.connect(lambda it: self.openRecent.emit(it.data(Qt.ItemDataRole.UserRole)))
        box.addWidget(self.recent)
        tip = QLabel("You can also drop files or folders onto this window. Each setting you "
                     "change shows the matching f3d command in the bar at the bottom.")
        tip.setWordWrap(True)
        tip.setMaximumWidth(560)
        tip.setStyleSheet("color: palette(placeholder-text);")
        box.addWidget(tip)
        row.addLayout(box)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(2)

    def set_recent(self, paths):
        self.recent.clear()
        for p in paths:
            if Path(p).exists():
                it = QListWidgetItem(f"{Path(p).name}    —    {Path(p).parent}")
                it.setData(Qt.ItemDataRole.UserRole, p)
                it.setToolTip(p)
                self.recent.addItem(it)
        has = self.recent.count() > 0
        self.recent.setVisible(has)
        self.recent_label.setVisible(has)

    def set_model_open(self, is_open: bool):
        self.buttons["back"].setVisible(is_open)


# --- shortcut sheet ----------------------------------------------------------------------------
def _clean(text: str) -> str:
    return text.replace("&&", "\0").replace("&", "").replace("\0", "&").rstrip("…").strip()


def app_shortcuts(window) -> list[tuple[str, str]]:
    seen, out = set(), []
    for a in window.findChildren(QAction):
        ks = a.shortcut()
        if ks.isEmpty() or not a.text():
            continue
        key = ks.toString(QKeySequence.SequenceFormat.NativeText)
        if (key, a.text()) in seen:
            continue
        seen.add((key, a.text()))
        out.append((key, _clean(a.text())))
    return sorted(out, key=lambda kv: kv[1].lower())


def f3d_bindings(viewport) -> list[tuple[str, list[tuple[str, str]]]]:
    """F3D's own key bindings and what they do, by group. Empty until F3D has drawn once
    (asking earlier crashes libf3d 4.0.1, upstream/FINDINGS.md #5)."""
    if viewport.engine is None or not getattr(viewport, "rendered", False):
        return []
    it = viewport.engine.interactor
    groups = []
    for g in it.get_bind_groups():
        rows = []
        for b in it.get_binds_for_group(g):
            doc, _val = it.get_binding_documentation(b)
            rows.append((b.format(), doc))
        groups.append((g, rows))
    return groups


def shortcut_sheet_html(window) -> str:
    e = html.escape

    def table(rows):
        return ("<table cellspacing=0 cellpadding=3>" + "".join(
            f"<tr><td style='padding-right:18px'><b><code>{e(k)}</code></b></td><td>{e(v)}</td></tr>"
            for k, v in rows) + "</table>")

    parts = [f"<h2>3dOpenView {e(__version__)} — keyboard and mouse</h2>",
             "<h3>3dOpenView (menus)</h3>", table(app_shortcuts(window)),
             "<h3>Mouse in the 3D view</h3><ul>"
             + "".join(f"<li>{e(m)}</li>" for m in catalogue.f3d_facts().get("mouse", []))
             + "</ul>",
             "<h3>Keys in the 3D view (from F3D)</h3>"
             "<p>Click the view first so it has the keyboard.</p>"]
    groups = f3d_bindings(window.viewport)
    if not groups:
        parts.append("<p><i>The 3D view is still starting; open this sheet again in a "
                     "moment to see F3D's keys.</i></p>")
    for g, rows in groups:
        parts.append(f"<h4>{e(g)}</h4>" + table(rows))
    parts.append(f"<p style='color:gray'>Mouse and key descriptions come from F3D "
                 f"{e(catalogue.f3d_facts()['f3d_version'])} (f3d.app, BSD-3-Clause).</p>")
    return "".join(parts)


class ShortcutSheet(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.setWindowTitle("Keyboard and Mouse Shortcuts")
        self.resize(760, 720)
        lay = QVBoxLayout(self)
        self.view = QTextBrowser()
        self.html = shortcut_sheet_html(window)
        self.view.setHtml(self.html)
        lay.addWidget(self.view)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        save = bb.addButton("Save as HTML…", QDialogButtonBox.ButtonRole.ActionRole)
        save.clicked.connect(self.save)
        printb = bb.addButton("Print…", QDialogButtonBox.ButtonRole.ActionRole)
        printb.clicked.connect(self.print_)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def save(self):
        p, _ = QFileDialog.getSaveFileName(self, "Save shortcut sheet",
                                           str(Path.home() / "3dopenview-shortcuts.html"),
                                           "HTML (*.html)")
        if p:
            Path(p).write_text("<!DOCTYPE html><meta charset=utf-8><title>3dOpenView shortcuts"
                               "</title>" + self.html, encoding="utf-8")

    def print_(self):
        from PySide6.QtPrintSupport import QPrintDialog, QPrinter
        printer = QPrinter()
        if QPrintDialog(printer, self).exec() == QDialog.DialogCode.Accepted:
            self.view.document().print_(printer)


# --- support -----------------------------------------------------------------------------------
def diagnostics(window=None) -> str:
    """Versions and graphics details to paste into a problem report."""
    import f3d
    from PySide6 import __version__ as pyside_version
    from PySide6.QtCore import qVersion
    info = f3d.Engine.get_lib_info()
    lines = [f"3dOpenView {__version__}",
             f"F3D {info.version_full} (VTK {info.vtk_version}, built {info.build_date})",
             f"Qt {qVersion()} / PySide6 {pyside_version}, Python {platform.python_version()}",
             f"OS {platform.platform()}, frozen={bool(getattr(sys, 'frozen', False))}",
             f"Qt platform {QGuiApplication.platformName()}"]
    if window is not None:
        gl = getattr(window.viewport, "gl_info", {}) or {}
        if gl:
            lines.append(f"OpenGL {gl.get('gl_version')} · {gl.get('renderer')} · "
                         f"{gl.get('vendor', '')}".rstrip(" ·"))
    return "\n".join(lines)


class ReportProblemDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.setWindowTitle("Report a Problem")
        self.resize(620, 360)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Please describe what you did and what happened, and include these "
                             "details (they contain no personal information):"))
        self.text = QTextBrowser()
        self.details = diagnostics(window)
        self.text.setPlainText(self.details)
        lay.addWidget(self.text, 1)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        copy = bb.addButton("Copy Details", QDialogButtonBox.ButtonRole.ActionRole)
        copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.details))
        web = bb.addButton("Open the Issue Page", QDialogButtonBox.ButtonRole.ActionRole)
        web.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(ISSUES_URL)))
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)


def about_html() -> str:
    import f3d
    from PySide6.QtCore import qVersion
    info = f3d.Engine.get_lib_info()
    return (f"<h3>3dOpenView {__version__}</h3>"
            "<p>A graphical front end for the F3D 3D viewer: every control shows the "
            "matching <code>f3d</code> command.</p>"
            f"<p>© 2026 Rajiv Tyagi, T&amp;C Technology. Free software under the GNU GPL "
            f"version 3 or later. <a href='{REPO_URL}'>{REPO_URL}</a></p>"
            "<p><b>Built on</b><br>"
            f"F3D {html.escape(info.version_full)} — f3d.app, BSD-3-Clause<br>"
            f"VTK {html.escape(info.vtk_version)} — Kitware, BSD-3-Clause<br>"
            f"Qt {qVersion()} with PySide6 — The Qt Company, LGPL-3.0<br>"
            f"Python {platform.python_version()} — PSF License</p>"
            "<p>3dOpenView is a separate project, not affiliated with F3D, Kitware or the Qt "
            "Company.</p>")


def welcome_container(viewport: QWidget, overlay: WelcomeOverlay) -> QWidget:
    """The 3D view with the welcome screen stacked over it in the same place. The view stays
    shown underneath so F3D starts at once (settings and commands work before any file)."""
    from PySide6.QtWidgets import QGridLayout
    w = QWidget()
    g = QGridLayout(w)
    g.setContentsMargins(0, 0, 0, 0)
    g.addWidget(viewport, 0, 0)
    g.addWidget(overlay, 0, 0)
    return w
