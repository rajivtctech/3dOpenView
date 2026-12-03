# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the Linux and Windows builds (SPEC M5).

    pyinstaller --clean --noconfirm packaging/3dopenview.spec

A folder build ("onedir"), not a single file: the batch renderer starts a second copy of
the program (`--batch-worker`), and a single-file build would unpack itself (~400 MB with
F3D and VTK) again each time. PyInstaller can't cross-compile, so CI runs this per OS.
"""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

ROOT = Path(SPECPATH).parent  # noqa: F821 (provided by PyInstaller)
WINDOWS = sys.platform == "win32"

datas = [(str(ROOT / "threedopenview" / "data"), "threedopenview/data"),
         (str(ROOT / "threedopenview" / "help"), "threedopenview/help"),
         # the User Guide, for Help › User Guide without a network (help_ui.guide_target)
         (str(ROOT / "docs" / "user-guide" / "USER_GUIDE.html"), "threedopenview/docs"),
         (str(ROOT / "docs" / "user-guide" / "guide.css"), "threedopenview/docs"),
         (str(ROOT / "docs" / "user-guide" / "images"), "threedopenview/docs/images")]
# F3D: its plugins (share/f3d/plugins/*.json) and the libraries it loads at run time.
datas += collect_data_files("f3d", include_py_files=False)
binaries = collect_dynamic_libs("f3d")

# Qt modules 3dOpenView never imports (it does need QtOpenGL, QtOpenGLWidgets and
# QtPrintSupport, so those stay).
excludes = [
    "tkinter", "pytest", "PIL",
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
    "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickWidgets", "PySide6.Qt3DCore",
    "PySide6.Qt3DRender", "PySide6.QtCharts", "PySide6.QtDataVisualization",
    "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets", "PySide6.QtNetwork",
    "PySide6.QtPdf", "PySide6.QtPdfWidgets", "PySide6.QtPositioning", "PySide6.QtLocation",
    "PySide6.QtSql", "PySide6.QtSvgWidgets", "PySide6.QtTest", "PySide6.QtBluetooth",
    "PySide6.QtSerialPort", "PySide6.QtSensors", "PySide6.QtWebSockets",
    "PySide6.QtWebChannel", "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtUiTools",
    "PySide6.QtXml", "PySide6.QtConcurrent", "PySide6.QtRemoteObjects", "PySide6.QtScxml",
    "PySide6.QtStateMachine", "PySide6.QtTextToSpeech", "PySide6.QtHttpServer",
    "PySide6.QtSpatialAudio", "PySide6.QtGraphs",
]

a = Analysis(  # noqa: F821
    [str(ROOT / "packaging" / "3dopenview_main.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=["threedopenview.self_test", "threedopenview.render",
                   "threedopenview.integration", "threedopenview.integration_ui",
                   "threedopenview.help_ui", "threedopenview.render_ui",
                   "threedopenview.config_ui", "PySide6.QtPrintSupport"],
    excludes=excludes,
    noarchive=False,
)
pyz = PYZ(a.pure)  # noqa: F821

exe = EXE(  # noqa: F821
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="3dopenview",
    # Windows: no console window behind the GUI; --self-test then writes REPORT, and the
    # batch worker writes to the pipe handle directly.
    console=not WINDOWS,
    icon=str(ROOT / "threedopenview" / "data" / "icons" / "3dopenview.ico"),
    upx=False,  # UPX-packed Qt DLLs have failed to load before (Sherpa)
    strip=False,
)
coll = COLLECT(  # noqa: F821
    exe, a.binaries, a.datas,
    upx=False, strip=False,
    name="3dopenview",
)
