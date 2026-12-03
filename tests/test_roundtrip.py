# SPDX-License-Identifier: GPL-3.0-or-later
"""M3 exit check: GUI → command → GUI gives the identical state (SPEC F-4)."""
import shlex
from pathlib import Path

import pytest

from conftest import FakeViewport
from test_controller import _non_default
from threedopenview import catalogue, cmdline
from threedopenview.controller import Controller, setting_mode
from threedopenview.controls import Text

DATA = Path(__file__).parent / "data"
MODEL = str(DATA / "wavy_arrays.vtk")

# Non-default values for CLI-only settings, by key (by type otherwise).
CLI_VALUES = {
    "--camera-position": Text("40,-30,20"), "--camera-focal-point": Text("5,5,0"),
    "--camera-view-up": Text("+Z"), "--camera-view-angle": 25.0,
    "--camera-direction": Text("-1,1,-1"), "--camera-zoom-factor": 1.5,
    "--camera-azimuth-angle": 20.0, "--camera-elevation-angle": 15.0,
    "--animation-time": 1.0, "--frame-rate": 60.0, "--max-size": 10.0,
    "--multi-file-mode": "all", "--multi-file-regex": Text(r"part(\d+)"),
    "--verbose": "debug", "--resolution": Text("800,600"), "--position": Text("10,20"),
    "--output": Text("/tmp/out.png"), "--rendering-backend": "egl",
    "--video-encoder": Text("libx264"), "--reference-threshold": 0.1,
    "--plugins-path": Text("/tmp/plugins"),
}
SKIP = {"--load-plugins": "needs a real plugin to load"}


def state_args(ctl):
    return ctl.command_args()


def engine_values(vp):
    o = vp.engine.options
    return {s.key: (o[s.key] if o.has_value(s.key) else None)
            for s in catalogue.settings() if s.libf3d}


def paste_into_fresh(args, qapp):
    vp = FakeViewport()
    ctl = Controller(vp)
    problems, files = ctl.apply_command(shlex.join(args))
    if files:
        vp.load(files, vp.up)
    return ctl, vp, problems


def cli_value(s):
    if s.key in CLI_VALUES:
        return CLI_VALUES[s.key]
    t = s.type.lower()
    if t == "bool":
        return True
    if s.enum:
        return s.enum[-1]
    if t == "int":
        return 3
    if t in ("double", "ratio"):
        return 0.5
    if t in ("path", "script"):
        return Text("/tmp/some file.json")
    return Text("abc")


def settable():
    for s in catalogue.settings():
        if setting_mode(s) in ("action", "special") or s.key in SKIP:
            continue
        yield s


def check_roundtrip(ctl, vp, qapp):
    args = state_args(ctl)
    ctl2, vp2, problems = paste_into_fresh(args, qapp)
    assert problems == []
    assert state_args(ctl2) == args
    assert engine_values(vp2) == engine_values(vp)
    assert ctl2.cli == ctl.cli
    return ctl2, vp2


def test_fresh_window_round_trips(ctl, fake_vp, qapp):
    fake_vp.load(MODEL)
    check_roundtrip(ctl, fake_vp, qapp)


@pytest.mark.parametrize("key", [s.key for s in settable()])
def test_each_setting_round_trips(key, ctl, fake_vp, qapp):
    fake_vp.load(MODEL)
    s = ctl.by_key[key]
    v = _non_default(s, fake_vp.engine.options) if s.libf3d else cli_value(s)
    assert ctl.apply(key, v), key
    check_roundtrip(ctl, fake_vp, qapp)


def test_combined_state_round_trips(ctl, fake_vp, qapp):
    fake_vp.load(MODEL)
    for key, v in [("model.coloring", "scivis"), ("model.scivis.array_name", Text("region")),
                   ("render.show_edges", True), ("render.background.color", [0.1, 0.2, 0.3]),
                   ("ui.font_file", Text("/tmp/a font.ttf")), ("scene.up_direction", Text("-Y+Z")),
                   ("--camera-direction", Text("+X")), ("--camera-elevation-angle", 30.0),
                   ("--verbose", "warning"), ("render.grid.enable", False)]:
        assert ctl.apply(key, v), key
    ctl2, vp2 = check_roundtrip(ctl, fake_vp, qapp)
    c1, c2 = fake_vp.engine.window.camera, vp2.engine.window.camera
    assert [round(a, 6) for a in c1.position] == [round(a, 6) for a in c2.position]


def test_pasted_shorthand_is_understood(ctl, fake_vp):
    problems, files = ctl.apply_command(f"f3d -xge -s scivis --coloring-array temperature "
                                        f"--up +Z -a {shlex.quote(MODEL)}")
    assert problems == [] and files == [MODEL]
    o = fake_vp.engine.options
    assert o["ui.axis"] and o["render.grid.enable"] and o["render.show_edges"]
    assert o["model.coloring"] == "scivis" and o["render.effect.antialiasing.mode"] == "fxaa"
    assert ctl.command_line().startswith("f3d ")


def test_paste_starts_from_f3d_defaults(ctl, fake_vp):
    ctl.apply("render.show_edges", True)
    ctl.apply("--verbose", "debug")
    problems, _ = ctl.apply_command("f3d --opacity=0.5")
    assert problems == []
    o = fake_vp.engine.options
    assert not o.has_value("render.show_edges") and o["model.color.opacity"] == 0.5
    assert not o["render.grid.enable"] and not o["ui.axis"]   # plain f3d has neither
    assert o["scene.up_direction"] == [0.0, 1.0, 0.0]         # F3D's default up
    assert ctl.cli == {}


def test_problems_are_reported_not_dropped(ctl, fake_vp):
    problems, _ = ctl.apply_command(
        "f3d --bogus --opacity=2 --edges=maybe -Dno.such=1 --version --grid --up")
    text = "\n".join(problems)
    for bit in ("--bogus", "--opacity", "--edges", "--up needs a value", "no.such", "--version"):
        assert bit in text, bit
    assert fake_vp.engine.options["render.grid.enable"] is True  # the good part applied


def test_define_and_reset(ctl, fake_vp):
    problems, _ = ctl.apply_command("f3d -Dui.cheatsheet=true --define=render.grid.enable=true "
                                    "--grid-subdivisions=4 -R render.grid.subdivisions")
    assert problems == []
    o = fake_vp.engine.options
    assert o["ui.cheatsheet"] and o["render.grid.enable"] and o["render.grid.subdivisions"] == 10


def test_relative_files_resolved_like_f3d(ctl, tmp_path, monkeypatch):
    (tmp_path / "next_to_model.stl").write_text("x")
    work = tmp_path / "work"
    work.mkdir()
    (work / "here.stl").write_text("x")
    monkeypatch.chdir(work)
    _, files = ctl.apply_command("f3d here.stl next_to_model.stl missing.stl", cwd=str(tmp_path))
    assert files == [str(work / "here.stl"), str(tmp_path / "next_to_model.stl"),
                     str(work / "missing.stl")]


def test_unbalanced_quote_is_an_error():
    with pytest.raises(cmdline.CommandError):
        cmdline.parse("f3d 'unclosed")


def test_next_word_is_the_value_even_with_a_dash():
    # as F3D's parser does (checked against the f3d program): --up -Y sets -Y
    p = cmdline.parse("f3d --up -Y --opacity -0.5 --edges file.stl")
    assert p.problems == []
    assert ("scene.up_direction", "-Y") in p.values and ("model.color.opacity", "-0.5") in p.values
    assert p.files == ["file.stl"]  # bool flags never take the next word
