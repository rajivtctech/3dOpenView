# SPDX-License-Identifier: GPL-3.0-or-later
"""The M1 shell builds offscreen, the level selector changes what is listed."""
import pytest
from PySide6.QtCore import QSettings

from threedopenview import catalogue
from threedopenview.app import MainWindow, setting_help_html

from pathlib import Path
DATA = Path(__file__).parent / "data"




def _expected(level):
    return sum(1 for s in catalogue.settings() if s.visible_at(level))


def test_starts_at_basic_and_lists_basic_settings(win):
    assert win.level == "basic"
    assert len(win.browser.rows) == _expected("basic")


@pytest.mark.parametrize("level", catalogue.LEVELS)
def test_level_selector(win, level):
    win.level_box.setCurrentIndex(catalogue.LEVELS.index(level))
    assert win.level == level
    assert len(win.browser.rows) == _expected(level)
    assert [a.data() for a in win.level_actions.actions() if a.isChecked()] == [level]


def test_level_is_remembered(qapp, tmp_path):
    prefs = QSettings(str(tmp_path / "p.ini"), QSettings.Format.IniFormat)
    w = MainWindow(prefs)
    w.set_level("expert")
    w.close()
    w2 = MainWindow(QSettings(str(tmp_path / "p.ini"), QSettings.Format.IniFormat))
    assert w2.level == "expert"
    w2.close()


def test_search_filters_rows(win):
    win.set_level("expert")
    win.browser.search.setText("grid")
    labels = [r.setting.label for r in win.browser.rows]
    assert labels and all("grid" in f"{r.setting.label} {r.setting.tip} {r.setting.key} "
                          f"{' '.join(r.setting.cli)}".lower() for r in win.browser.rows)


def test_panels_listed_in_order(win):
    names = [win.browser.nav.item(i).data(0x0100) for i in range(win.browser.nav.count())]
    assert names == list(catalogue.PANELS)


def test_help_html_has_cli_engine_name_and_attribution():
    s = next(s for s in catalogue.settings() if s.key == "render.effect.antialiasing.mode")
    h = setting_help_html(s)
    assert "--anti-aliasing" in h and "render.effect.antialiasing.mode" in h
    assert "fxaa" in h and "BSD-3-Clause" in h


def test_command_bar_without_engine_is_plain_f3d(win):
    # offscreen Qt has no OpenGL: the window still builds and shows a valid command
    assert win.command_bar.edit.text() == "f3d"


def test_markdown_subset():
    from threedopenview.app import md_to_html
    h = md_to_html("Intro.\n\n- One `a`\n- Two _b_\n\nSee [docs](x.md). snake_case_name")
    assert "<ul><li>One <code>a</code></li><li>Two <i>b</i></li></ul>" in h
    assert "See docs." in h and "snake_case_name" in h


def test_tips_shown_verbatim_and_numbers_get_spin_boxes(win):
    from PySide6.QtWidgets import QLabel
    from threedopenview.controls import NumberEditor
    win.set_level("expert")
    row = win.browser.row("render.grid.absolute")
    tips = [lb.text() for lb in row.findChildren(QLabel)]
    assert row.setting.tip in tips and not any("&#" in t for t in tips)
    assert isinstance(win.browser.row("render.grid.subdivisions").editor, NumberEditor)


def test_command_bar_editing_pauses_live_updates(win):
    bar = win.command_bar
    bar.edit.setText("f3d --edges")
    bar.edit.textEdited.emit("f3d --edges")
    assert bar.dirty and bar.apply_btn.isVisibleTo(win)
    bar.set_command("f3d --grid")            # a live update while editing
    assert bar.edit.text() == "f3d --edges"
    bar.revert()
    assert not bar.dirty and bar.edit.text() == "f3d --grid"


def test_command_bar_enter_requests_apply(win):
    got = []
    win.command_bar.applyRequested.disconnect()
    win.command_bar.applyRequested.connect(got.append)
    win.command_bar.edit.setText("f3d -e")
    win.command_bar.edit.textEdited.emit("f3d -e")
    win.command_bar.edit.returnPressed.emit()
    assert got == ["f3d -e"]


def test_settings_menu_and_dialogs_build(win):
    from threedopenview.config_ui import ConfigEditor, F3DConfigLocations, cell_to_json
    titles = [a.text() for a in win.settings_menu.actions()]
    assert "&Load Settings File…" in titles and "&Presets" in titles
    win.preset_menu.rebuild()
    names = [a.text() for a in win.preset_menu.actions()]
    assert any(n.startswith("CAD review") for n in names)
    ed = ConfigEditor(win)
    ed.options.add_row("edges", "true")
    ed.options.add_row("nonsense", "1")
    ed._check_names()
    ed._store()
    assert ed.blocks[0].options == {"edges": True, "nonsense": 1}
    assert ed.options.item(1, 0).toolTip()            # unknown name flagged
    F3DConfigLocations(win)
    assert [cell_to_json(x) for x in ("true", "3", "0.5", "[1, 2]", "#fff")] == \
        [True, 3, 0.5, [1, 2], "#fff"]


def test_config_editor_saves_and_reloads(win, tmp_path):
    from threedopenview.config_ui import ConfigEditor
    ed = ConfigEditor(win)
    ed.options.add_row("grid", "true")
    ed.add_block()
    ed.match_type.setCurrentIndex(ed.match_type.findData("glob"))
    ed.match.setText("*.stl")
    ed.options.add_row("edges", "true")
    ed.path = tmp_path / "s.json"
    assert ed.save()
    ed2 = ConfigEditor(win, str(ed.path))
    assert [b.to_json() for b in ed2.blocks] == [
        {"options": {"grid": True}},
        {"match-type": "glob", "match": "*.stl", "options": {"edges": True}}]


def _live(win, qapp, model="lblock.stl"):
    """Show the window so the real F3D engine starts, and open a model."""
    win.show()
    for _ in range(5):
        qapp.processEvents()
    win.viewport.grabFramebuffer()
    ctx = win.viewport.context()
    if ctx is None or not ctx.isValid():
        # Qt's 'offscreen' platform gives OpenGL on Linux (Mesa) but not on Windows; there
        # the real window is checked by test_integration.py::test_self_test_passes instead
        pytest.skip("no OpenGL context on this Qt platform")
    loaded = []
    win.viewport.fileLoaded.connect(loaded.append)
    win.open_files([str(DATA / model)])
    import time
    end = time.monotonic() + 30
    while not loaded and time.monotonic() < end:   # the load starts after a short delay
        qapp.processEvents()
        win.viewport.grabFramebuffer()
        time.sleep(0.01)
    assert loaded, "the model did not load"
    for _ in range(3):
        qapp.processEvents()
    win.viewport.grabFramebuffer()


def _wait_runner(qapp, runner, msecs=120000):
    import time
    end = time.monotonic() + msecs / 1000
    while runner.running and time.monotonic() < end:
        qapp.processEvents()
        runner.proc and runner.proc.waitForReadyRead(50)
    qapp.processEvents()


def test_render_dialogs_build(win, qapp, tmp_path):
    from threedopenview.render_ui import BatchDialog, SaveImageDialog
    _live(win, qapp)
    d = SaveImageDialog(win)
    d.path.setText(str(tmp_path / "x.png"))
    job = d.job()
    assert job["view"] == "camera" and job["camera"]["view_angle"] > 0
    assert job["items"][0]["files"] == [str(DATA / "lblock.stl")]
    assert "scene.up_direction" not in job["options"] and job["up"] == "+Z"
    b = BatchDialog(win)
    b.add_paths([str(DATA)])
    assert len(b.models()) >= 4
    b.turntable.setChecked(True)
    assert b.job()["turntable"] == 36 and b.job()["view"] == "isometric"


def test_save_image_through_worker(win, qapp, tmp_path):
    from PySide6.QtGui import QImage
    from threedopenview.render_ui import SaveImageDialog
    _live(win, qapp)
    d = SaveImageDialog(win)
    d.path.setText(str(tmp_path / "shot"))
    d.size_row.w.setValue(300)
    d.size_row.h.setValue(200)
    d.accept()
    _wait_runner(qapp, win.render_runner)
    img = QImage(str(tmp_path / "shot.png"))
    assert (img.width(), img.height()) == (300, 200)


def test_set_view_turns_the_live_camera(win, qapp):
    _live(win, qapp)
    cam = win.viewport.engine.window.camera
    win.ctl.set_view("top")
    for _ in range(10):
        qapp.processEvents()
    win.viewport.grabFramebuffer()   # runs the deferred camera change
    fp, pos = cam.focal_point, cam.position
    assert pos[2] > fp[2] and abs(pos[0] - fp[0]) < 1e-6 and abs(pos[1] - fp[1]) < 1e-6
