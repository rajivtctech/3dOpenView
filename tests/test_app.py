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


def test_command_bar_shows_up_direction(win):
    win.up_box.setCurrentIndex(win.up_box.findData("+Y"))
    assert win.command_bar.edit.text() == "f3d --up=+Y"


def test_markdown_subset():
    from threedopenview.app import md_to_html
    h = md_to_html("Intro.\n\n- One `a`\n- Two _b_\n\nSee [docs](x.md). snake_case_name")
    assert "<ul><li>One <code>a</code></li><li>Two <i>b</i></li></ul>" in h
    assert "See docs." in h and "snake_case_name" in h
