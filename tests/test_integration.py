# SPDX-License-Identifier: GPL-3.0-or-later
"""Default viewer (SPEC F-12), help pieces (F-10) and the self-test (F-11)."""
import os
import shutil
import subprocess
import sys
import xml.dom.minidom
from pathlib import Path

import pytest

from threedopenview import integration as ig

GLOBS = {"stl": ["model/stl", "application/sla"], "3ds": "application/x-nintendo-3ds-rom",
         "obj": "application/x-tgif", "gltf": "model/gltf+json", "ply": "model/x-ply"}


def test_file_types_are_3d_only():
    exts = {t.ext for t in ig.file_types()}
    assert {"stl", "obj", "step", "gltf", "glb", "ply", "3mf", "vtk"} <= exts
    assert not exts & (ig.IMAGE_EXT | ig.GENERIC_EXT)


def test_classify_and_default_choice():
    types = ig.file_types()
    kinds = ig.classify(types, GLOBS)
    assert kinds["stl"] == "known" and kinds["step"] == "new" and kinds["3ds"] == "conflict"
    chosen = ig.default_choice(types, GLOBS)
    assert "stl" in chosen and "step" in chosen
    assert "3ds" not in chosen          # a game ROM type: left alone by default
    assert "obj" in chosen              # TGIF drawings lose to Wavefront OBJ


def test_linux_plan_associates_known_and_defines_the_rest():
    types = ig.file_types()
    assoc, define = ig.linux_plan(types, {"stl", "step", "stp", "obj", "ply"}, GLOBS)
    assert {"model/stl", "application/sla", "model/x-ply"} <= set(assoc)  # system names kept
    by_ext = {ext: (mime, w) for mime, ext, _d, w in define}
    assert "stl" not in by_ext                                   # never redefined
    assert by_ext["step"][1] == 50 and by_ext["stp"][0] == by_ext["step"][0]
    assert by_ext["obj"] == ("application/x-3dopenview-obj", 60)  # own name, wins the glob
    doc = xml.dom.minidom.parseString(ig.mime_package_xml(define))
    globs = [g.getAttribute("pattern") for g in doc.getElementsByTagName("glob")]
    assert "*.step" in globs and "*.obj" in globs


def test_desktop_entry_quotes_paths():
    text = ig.desktop_entry(["/opt/My Apps/3dopenview"], ["model/stl", "model/obj"])
    assert 'Exec="/opt/My Apps/3dopenview" %F' in text
    assert "MimeType=model/stl;model/obj;" in text and "Icon=3dopenview" in text


@pytest.mark.skipif(sys.platform != "linux" or not shutil.which("update-mime-database")
                    or not shutil.which("xdg-mime"), reason="needs shared-mime-info and xdg-utils")
def test_register_linux_end_to_end(tmp_path, monkeypatch):
    data, cfg = tmp_path / "data", tmp_path / "config"
    monkeypatch.setenv("XDG_DATA_HOME", str(data))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(cfg))
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "")            # xdg-mime's generic mode
    monkeypatch.delenv("KDE_FULL_SESSION", raising=False)
    monkeypatch.delenv("GNOME_DESKTOP_SESSION_ID", raising=False)
    monkeypatch.delenv("DESKTOP_SESSION", raising=False)
    report = ig.register_linux(set_default=True, cmd=["/opt/3dopenview/3dopenview"])
    desktop = data / "applications" / "3dopenview.desktop"
    assert desktop.exists() and (data / "mime" / "packages" / "3dopenview.xml").exists()
    assert (data / "icons" / "hicolor" / "256x256" / "apps" / "3dopenview.png").exists()
    assert "Exec=/opt/3dopenview/3dopenview %F" in desktop.read_text(encoding="utf-8")
    # the merged MIME database now knows *.step, and the default for it is 3dOpenView
    globs2 = (data / "mime" / "globs2").read_text(encoding="utf-8")
    step_mime = next(ln.split(":")[1] for ln in globs2.splitlines() if ln.endswith(":*.step"))
    q = subprocess.run(["xdg-mime", "query", "default", step_mime], capture_output=True,
                       text=True)
    assert q.stdout.strip() == "3dopenview.desktop", report
    assert step_mime in ig.system_globs()["step"]  # the system view now includes ours

    ig.unregister_linux()
    assert not desktop.exists()
    q = subprocess.run(["xdg-mime", "query", "default", step_mime], capture_output=True,
                       text=True)
    assert q.stdout.strip() != "3dopenview.desktop"


def test_windows_plan():
    cmd = [r"C:\Program Files\3dOpenView\3dopenview.exe"]
    plan = ig.windows_plan(cmd, ["stl", "step"])
    d = {(k, n): v for k, n, v in plan}
    cls = r"Software\Classes"
    assert d[(fr"{cls}\3dOpenView.Model\shell\open\command", "")] == \
        r'"C:\Program Files\3dOpenView\3dopenview.exe" "%1"'
    assert (fr"{cls}\.stl\OpenWithProgids", "3dOpenView.Model") in d
    assert d[(fr"{ig.CAPABILITIES}\FileAssociations", ".step")] == "3dOpenView.Model"
    assert d[(r"Software\RegisteredApplications", "3dOpenView")] == ig.CAPABILITIES
    assert (fr"{cls}\Applications\3dopenview.exe\SupportedTypes", ".stl") in d
    # started through Python (from source): no Applications key for python.exe
    src = ig.windows_plan([r"C:\Py\pythonw.exe", "-m", "threedopenview"], ["stl"])
    assert not any("\\Applications\\" in k for k, _, _ in src)
    trees, values = ig.windows_removal(["stl"])
    assert fr"{cls}\3dOpenView.Model" in trees and ig.CAPABILITIES in trees
    assert ig.VENDOR_KEY not in trees      # it also holds the program's preferences
    assert (fr"{cls}\.stl\OpenWithProgids", "3dOpenView.Model") in values


def test_shortcut_sheet_and_diagnostics(win, qapp):
    from threedopenview.help_ui import diagnostics, shortcut_sheet_html
    html = shortcut_sheet_html(win)
    assert "Ctrl+E" in html and "Save Image" in html
    assert "rotate around the focal point" in html          # F3D's own mouse text
    assert "3dOpenView" in diagnostics(win) and "F3D" in diagnostics(win)


def test_default_viewer_dialog_builds(win, qapp):
    from threedopenview.integration_ui import DefaultViewerDialog
    d = DefaultViewerDialog(win)
    assert d.table.rowCount() == len(ig.file_types())
    assert "stl" in d.chosen()


@pytest.mark.skipif(sys.platform == "linux" and not (os.environ.get("DISPLAY")
                                                     or os.environ.get("WAYLAND_DISPLAY")),
                    reason="the window check needs a display (CI uses Xvfb)")
def test_self_test_passes(tmp_path):
    report = tmp_path / "report.txt"
    # a real display platform: Qt's 'offscreen' platform has no QOpenGLWidget
    env = {k: v for k, v in os.environ.items() if k != "QT_QPA_PLATFORM"}
    r = subprocess.run([sys.executable, "-m", "threedopenview", "--self-test", str(report)],
                       capture_output=True, text=True, timeout=300, env=env,
                       cwd=Path(__file__).parent.parent)
    assert report.exists(), f"exit {r.returncode}, no report:\n{r.stderr[-3000:]}"
    text = report.read_text(encoding="utf-8")
    assert r.returncode == 0, text + r.stderr[-2000:]
    assert text.strip().endswith("RESULT: PASS")


def test_system_globs_keeps_equal_weight_aliases(tmp_path):
    g = tmp_path / "share" / "mime"
    g.mkdir(parents=True)
    (g / "globs2").write_text("# comment\n50:model/stl:*.stl\n50:application/sla:*.stl\n"
                              "40:text/plain:*.stl\n60:model/x-ply:*.ply\n50:text/x:*.ply\n")
    found = ig.system_globs([tmp_path / "share"])
    assert found["stl"] == ["model/stl", "application/sla"] and found["ply"] == ["model/x-ply"]
