# SPDX-License-Identifier: GPL-3.0-or-later
"""SPEC 5.1 / M1 exit check: every F3D option has help, and the catalogue matches F3D."""
from collections import Counter

import f3d
import pytest

import gen_catalogue
from threedopenview import catalogue


def test_generated_catalogue_is_up_to_date():
    data, problems = gen_catalogue.build()
    fatal = [p for p in problems if not p.endswith("(ignored)")]
    assert not fatal, fatal
    text = gen_catalogue.json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    assert gen_catalogue.OUT.read_text(encoding="utf-8") == text, "run tools/gen_catalogue.py"


def test_catalogue_matches_installed_engine():
    facts = catalogue.f3d_facts()
    assert facts["f3d_version"] == f3d.__version__
    engine = f3d.Engine.create_none()  # keep the reference: options die with the engine
    o = engine.options
    names = set(o.get_all_names())
    assert names == set(facts["libf3d_options"])
    for n in names:
        assert str(o.get_type(n)).split(".")[-1].lower() == facts["libf3d_options"][n]["type"], n


@pytest.mark.parametrize("problem", ["missing", "stale", "incomplete", "bad_level",
                                     "basic_without_help"])
def test_help_coverage(problem):
    assert catalogue.coverage()[problem] == []


def test_every_setting_counted_once():
    keys = [s.key for s in catalogue.settings()]
    assert len(keys) == len(set(keys)) == len(catalogue.setting_keys())
    facts = catalogue.f3d_facts()
    n_cli_only = sum(1 for c in facts["cli_options"] if not c["libf3d"])
    assert len(keys) == len(facts["libf3d_options"]) + n_cli_only


def test_enum_options_have_values():
    for s in catalogue.settings():
        if s.libf3d and catalogue.f3d_facts()["libf3d_options"][s.key].get("domain") == "enum":
            assert s.enum, s.key


def test_levels_are_cumulative():
    counts = {lv: sum(len(g) for groups in catalogue.by_panel(lv).values()
                      for g in groups.values()) for lv in catalogue.LEVELS}
    assert 0 < counts["basic"] < counts["standard"] < counts["expert"]
    assert counts["expert"] == len(catalogue.settings())


def test_every_panel_has_settings_and_basic_is_small():
    per_panel = Counter(s.panel for s in catalogue.settings())
    assert set(per_panel) == set(catalogue.PANELS)
    basic = [s for s in catalogue.settings() if s.level == "basic"]
    assert len(basic) <= 15, "Basic level should stay short and beginner-friendly"


def test_tips_are_one_line_and_short():
    for s in catalogue.settings():
        assert "\n" not in s.tip, s.key
        assert len(s.tip) <= 120, (s.key, len(s.tip))
