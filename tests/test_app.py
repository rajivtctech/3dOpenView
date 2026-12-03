# SPDX-License-Identifier: GPL-3.0-or-later
"""The M1 shell builds offscreen, the level selector changes what is listed."""
import pytest
from PySide6.QtCore import QSettings

from threedopenview import catalogue
from threedopenview.app import MainWindow, setting_help_html


@pytest.fixture
def win(qapp, tmp_path):
    prefs = QSettings(str(tmp_path / "prefs.ini"), QSettings.Format.IniFormat)
    w = MainWindow(prefs)
    yield w
    w.close()
    w.deleteLater()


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
