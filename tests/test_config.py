# SPDX-License-Identifier: GPL-3.0-or-later
"""Settings files and presets (SPEC F-5, F-8)."""
import json
from pathlib import Path

import pytest

from threedopenview import config
from threedopenview.controls import Text

DATA = Path(__file__).parent / "data"
MODEL = str(DATA / "wavy_arrays.vtk")

DOC_EXAMPLE = """[
  {"options": {"background-color": "0.7,0.7,0.7", "color": "0.5,0.1,0.1",
               "anti-aliasing": true, "axis": true, "roughness": 0.2, "grid": true,
               "coloring-mode": "scivis"}},
  {"match": ".*vt.", "options": {"edges": true}},
  {"match-type": "glob", "match": "**/*gl{tf,b}", "options": {"ambient-occlusion": true}},
  {"match": ".*mhd", "options": {"volume": true}, "bindings": {"O": "set_camera isometric"}}
]"""


def test_reads_f3d_doc_example_and_keeps_everything(tmp_path):
    blocks = config.loads(DOC_EXAMPLE)
    assert len(blocks) == 4 and blocks[2].match_type == "glob"
    p = tmp_path / "c.json"
    config.write(p, blocks)
    assert json.loads(p.read_text()) == json.loads(DOC_EXAMPLE)


@pytest.mark.parametrize("block,name,hit", [
    ({"match": ".*vt."}, "/data/a.vtk", True),
    ({"match": ".*vt."}, "/data/a.stl", False),
    ({"match-type": "glob", "match": "**/*gl{tf,b}"}, "/x/y/m.glb", True),
    ({"match-type": "glob", "match": "*vt?"}, "/x/m.vtu", True),
    ({"match-type": "glob", "match": "*vt?"}, "/x/m.stl", False),
    ({"match-type": "exact", "match": "/p/q.mhd"}, "/p/q.mhd", True),
    ({}, "/anything.obj", True),
])
def test_matching(block, name, hit):
    assert config.matches(config.Block.from_json(block), name) is hit


def test_bad_files_are_errors():
    for text in ("{", '"x"', '[{"options": 3}]', '[{"match-type": "fuzzy"}]'):
        with pytest.raises(config.ConfigError):
            config.loads(text)


def test_atomic_write_keeps_backup(tmp_path):
    p = tmp_path / "c.json"
    config.write(p, [config.Block(options={"axis": True})])
    backup = config.write(p, [config.Block(options={"grid": True})])
    assert json.loads(backup.read_text()) == [{"options": {"axis": True}}]
    assert json.loads(p.read_text()) == [{"options": {"grid": True}}]
    assert not list(tmp_path.glob(".*.tmp"))


def test_resolve_names():
    assert config.resolve("edges") == ("render.show_edges", False)
    assert config.resolve("!axis") == ("ui.axis", True)
    assert config.resolve("render.grid.enable") == ("render.grid.enable", False)
    assert config.resolve("frame-rate") == ("--frame-rate", False)
    assert config.resolve("nonsense") == (None, False)


def test_apply_blocks_for_the_current_file(ctl, fake_vp):
    fake_vp.load(MODEL)
    problems = ctl.apply_blocks(config.loads(DOC_EXAMPLE))
    assert problems == []
    o = fake_vp.engine.options
    assert o["render.show_edges"] is True               # .*vt. matched
    assert o["model.coloring"] == "scivis" and o["ui.axis"]
    assert o["model.volume.enable"] is False            # .*mhd did not
    assert fake_vp.up == "+Z"                           # Up kept
    assert o["render.effect.antialiasing.mode"] == "fxaa"  # JSON true = the implicit value


def test_apply_reports_problems(ctl, fake_vp):
    fake_vp.load(MODEL)
    problems = ctl.apply_blocks(config.loads(
        '[{"options": {"nonsense": 1, "input": "x.stl", "opacity": 7, "!grid": true}}]'))
    text = "\n".join(problems)
    assert "nonsense" in text and "input" in text and "opacity" in text and "imperative" in text
    assert fake_vp.engine.options["render.grid.enable"] is True


def test_state_block_round_trips_through_a_file(ctl, fake_vp, tmp_path):
    fake_vp.load(MODEL)
    ctl.apply("render.show_edges", True)
    ctl.apply("model.color.rgb", [0.2, 0.4, 0.6])
    ctl.apply("--frame-rate", 50.0)
    before = ctl.command_args()
    p = tmp_path / "s.json"
    config.write(p, [config.state_block(ctl)])
    opts = json.loads(p.read_text())[0]["options"]
    assert opts["edges"] is True and opts["color"] == "#336699" and opts["frame-rate"] == 50.0
    ctl.reset_all("app")
    assert ctl.apply_blocks(config.read(p)) == []
    assert ctl.command_args() == before


def test_preset_leaves_out_model_specific_settings(ctl, fake_vp):
    fake_vp.load(MODEL)
    ctl.apply("--camera-direction", Text("+X"))
    ctl.apply("render.show_edges", True)
    opts = config.state_block(ctl, for_preset=True).options
    assert "edges" in opts and "up" not in opts and "camera-direction" not in opts


@pytest.mark.parametrize("name,path,builtin", config.list_presets(Path("/nonexistent")))
def test_builtin_presets_apply_cleanly(name, path, builtin, ctl, fake_vp):
    assert builtin
    fake_vp.load(MODEL)
    assert ctl.apply_blocks(config.read(path)) == [], name


def test_user_preset_overrides_builtin(tmp_path):
    (tmp_path / "Presentation.json").write_text('[{"options": {"axis": true}}]')
    (tmp_path / "Mine.json").write_text('[{"options": {"grid": true}}]')
    found = {n: (p, b) for n, p, b in config.list_presets(tmp_path)}
    assert found["Presentation"] == (tmp_path / "Presentation.json", False)
    assert found["Mine"][1] is False and found["CAD review"][1] is True


def test_preset_names_are_checked():
    assert config.safe_name(" My look ") == "My look"
    for bad in ("", "a/b", ".hidden", "x:y"):
        with pytest.raises(config.ConfigError):
            config.safe_name(bad)


def test_f3d_config_locations_include_user_dir():
    places = [p for p, _ in config.f3d_config_files()]
    tails = [tuple(Path(p).parts[-2:]) for p in places]   # "\\" on Windows, "/" elsewhere
    assert ("f3d", "config.json") in tails
    assert ("f3d", "config.d") in tails


def test_preset_keeps_camera_and_model_settings(ctl, fake_vp):
    fake_vp.load(MODEL)
    ctl.apply("--camera-direction", Text("-1,1,-1"))
    ctl.apply("--animation-time", 1.0)
    path = next(p for n, p, b in config.list_presets(Path("/x")) if n == "CAD review")
    assert ctl.apply_blocks(config.read(path), keep=sorted(config.NOT_IN_PRESETS)) == []
    args = ctl.command_args()
    assert "--camera-direction=-1,1,-1" in args and "--animation-time=1" in args
    assert "--edges" in args and "--up=+Z" in args
