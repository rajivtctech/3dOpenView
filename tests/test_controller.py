# SPDX-License-Identifier: GPL-3.0-or-later
"""Controller: applying settings to a real (offscreen) engine and building the command."""
import shlex
from pathlib import Path

import pytest

from threedopenview import catalogue
from threedopenview.controller import parse_direction, setting_mode
from threedopenview.controls import UNSET, Text

DATA = Path(__file__).parent / "data"


FRESH = ["f3d", "--anti-aliasing=fxaa", "--axis", "--grid", "--up=+Z"]


def test_fresh_command_reproduces_app_defaults(ctl):
    # 3dOpenView starts with axes, grid, FXAA and Z up; plain f3d has none of them,
    # so the command names them (order: catalogue order)
    assert sorted(ctl.command_args()[1:]) == sorted(FRESH[1:])
    assert not any(ctl.is_changed(s) for s in catalogue.settings())


def test_reset_returns_to_app_default_not_f3d_default(ctl, fake_vp):
    ctl.apply("render.grid.enable", False)
    assert ctl.is_changed(ctl.by_key["render.grid.enable"])
    assert "--grid" not in ctl.command_args()
    ctl.reset("render.grid.enable")
    assert fake_vp.engine.options["render.grid.enable"] is True
    assert "--grid" in ctl.command_args()


def test_reset_up_returns_to_file_default(ctl, fake_vp):
    fake_vp.load(str(DATA / "slide_anim.gltf"))  # glTF defaults to Y up
    ctl.apply("scene.up_direction", Text("+X"))
    ctl.reset("scene.up_direction")
    assert fake_vp.engine.options["scene.up_direction"] == [0.0, 1.0, 0.0]
    assert not ctl.is_changed(ctl.by_key["scene.up_direction"])


def test_bool_option_reaches_engine_and_command(ctl, fake_vp):
    ctl.apply("render.show_edges", True)
    assert fake_vp.engine.options["render.show_edges"] is True
    assert "--edges" in ctl.command_args()
    ctl.apply("render.show_edges", False)
    assert "--edges=false" in ctl.command_args()  # optional bool set to false is explicit
    ctl.reset("render.show_edges")
    assert not fake_vp.engine.options.has_value("render.show_edges")
    assert sorted(ctl.command_args()[1:]) == sorted(FRESH[1:])


def test_default_value_is_not_in_command(ctl):
    ctl.apply("render.grid.subdivisions", 10)  # F3D default
    assert not any(a.startswith("--grid-subdivisions") for a in ctl.command_args())
    ctl.apply("render.grid.subdivisions", 4)
    assert "--grid-subdivisions=4" in ctl.command_args()


def test_enum_validation_rejects_bad_value(ctl, fake_vp):
    errors = []
    ctl.error.connect(lambda t, m: errors.append(m))
    assert ctl.apply("render.effect.antialiasing.mode", "bogus") is False
    assert errors and fake_vp.engine.options["render.effect.antialiasing.mode"] == "fxaa"
    ctl.apply("render.effect.antialiasing.mode", "ssaa")
    assert "--anti-aliasing=ssaa" in ctl.command_args()


def test_color_text_goes_through_f3ds_parser(ctl, fake_vp):
    ctl.apply("render.background.color", Text("rgb(255, 255, 255)"))
    assert fake_vp.engine.options["render.background.color"] == [1.0, 1.0, 1.0]
    assert "--background-color=#ffffff" in ctl.command_args()


def test_unparseable_text_reports_error(ctl):
    errors = []
    ctl.error.connect(lambda t, m: errors.append(m))
    assert ctl.apply("render.grid.color", Text("not a colour")) is False
    assert errors


def test_option_without_cli_flag_uses_define(ctl):
    ctl.apply("ui.cheatsheet", True)
    assert "-Dui.cheatsheet=true" in ctl.command_args()


def test_on_load_option_reloads_file(ctl, fake_vp):
    ctl.apply("model.checkerboard.enable", True)
    assert fake_vp.reloads == 1


def test_up_direction(ctl, fake_vp):
    ctl.apply("scene.up_direction", Text("+Z"))
    assert fake_vp.up == "+Z" and "--up=+Z" in ctl.command_args()
    ctl.apply("scene.up_direction", Text("-y+z"))
    assert "--up=-Y+Z" in ctl.command_args()


def test_unset_resets_optional(ctl, fake_vp):
    ctl.apply("model.color.opacity", 0.5)
    assert "--opacity=0.5" in ctl.command_args()
    ctl.apply("model.color.opacity", UNSET)
    assert not fake_vp.engine.options.has_value("model.color.opacity")


def test_command_only_setting_goes_into_command(ctl):
    s = ctl.by_key["--resolution"]
    assert setting_mode(s) == "command"
    ctl.apply("--resolution", Text("1920,1080"))
    assert "--resolution=1920,1080" in ctl.command_args()


def test_command_line_is_shell_quoted(ctl, fake_vp):
    ctl.apply("ui.font_file", Text("/tmp/my font.ttf"))
    line = ctl.command_line()
    assert "--font-file=/tmp/my font.ttf" in shlex.split(line)


def test_camera_settings_place_the_camera(ctl, fake_vp):
    fake_vp.load(str(DATA / "lblock.stl"))
    ctl.apply("--camera-position", Text("100,0,0"))
    ctl.apply("--camera-focal-point", Text("0,0,0"))
    cam = fake_vp.engine.window.camera
    assert tuple(round(v, 6) for v in cam.position) == (100, 0, 0)
    assert "--camera-position=100,0,0" in ctl.command_args()
    # azimuth applied last, after position
    ctl.apply("--camera-azimuth-angle", 90.0)
    x, y, z = cam.position
    assert abs(x) < 1e-6 and abs((y * y + z * z) ** 0.5 - 100) < 1e-3


def test_camera_settings_reapplied_after_load(ctl, fake_vp):
    ctl.apply("--camera-direction", Text("-Z"))
    fake_vp.load(str(DATA / "lblock.stl"))
    cam = fake_vp.engine.window.camera
    d = [f - p for f, p in zip(cam.focal_point, cam.position)]
    assert d[2] < 0 and abs(d[0]) < 1e-6 and abs(d[1]) < 1e-6


def test_animation_time(ctl, fake_vp):
    fake_vp.load(str(DATA / "slide_anim.gltf"))
    ctl.apply("--animation-time", Text("1"))
    assert "--animation-time=1" in ctl.command_args()


def test_frame_rate_live(ctl, fake_vp):
    ctl.apply("--frame-rate", Text("60"))
    assert fake_vp.fps == 60.0


def test_actions_emit_info(ctl, fake_vp):
    got = []
    ctl.infoRequested.connect(lambda t, b: got.append((t, b)))
    ctl.apply("--list-bindings", True)  # before the first frame: must not crash (FINDINGS #5)
    assert "still starting" in got.pop()[1]
    fake_vp.load(str(DATA / "lblock.stl"))
    fake_vp.render()                    # the real view has drawn a frame by now
    for k in ("--version", "--list-readers", "--list-bindings", "--list-rendering-backends",
              "--help"):
        ctl.apply(k, True)
    assert len(got) == 5
    assert "STL" in got[1][1] and "<table" in got[2][1]


@pytest.mark.parametrize("text,vec", [("+Z", [0, 0, 1]), ("-y+z", [0, -1, 1]),
                                      ("1,2,3", [1, 2, 3])])
def test_parse_direction(text, vec):
    assert parse_direction(text) == vec


def test_model_info_from_load_log(fake_vp):
    fake_vp.load(str(DATA / "wavy_arrays.vtk"))
    info = fake_vp.info
    assert info.readers == ["VTKLegacy"]
    assert info.array_names() == ["temperature", "velocity", "normals", "uv", "region"]
    vel = next(a for a in info.arrays if a.name == "velocity")
    assert vel.association == "point" and vel.components == 3
    assert "0 ≤ x ≤ 10" in info.bounds
    fake_vp.load(str(DATA / "slide_anim.gltf"))
    assert fake_vp.info.animations == ["slide"] and fake_vp.info.time_range == (0.0, 2.0)


def test_every_engine_setting_applies(ctl, fake_vp):
    """M2 exit check, data side: every engine option accepts a non-default value through
    the controller and shows up in the command."""
    o = fake_vp.engine.options
    for s in catalogue.settings():
        if not s.libf3d:
            continue
        v = _non_default(s, o)
        if v is None:
            continue
        assert ctl.apply(s.key, v), s.key
        assert ctl.is_changed(s), s.key
        in_cmd = any(a.split("=")[0] in (s.cli_flag, f"-D{s.key}") for a in ctl.command_args())
        assert in_cmd == ctl.differs_from_f3d(s), s.key
        ctl.reset(s.key)
        assert not ctl.is_changed(s), s.key


def _non_default(s, o):
    if s.key == "scene.force_reader":
        return Text("VTKLegacy")
    t = s.type
    cur = o[s.key] if o.has_value(s.key) else None
    if t == "bool":
        return not cur if cur is not None else True
    if s.enum:
        return next(v for v in s.enum if v != cur)
    if t in ("int", "double", "ratio"):
        if s.range:
            lo, hi = s.range["min"], s.range["max"]
            v = (lo + hi) / 2
            v = int(v) if t == "int" else v
            return v if v != cur else lo
        return 3 if t == "int" else 0.5
    if t == "color":
        return [0.25, 0.5, 0.75]
    if t == "direction":
        return Text("+X")
    if t == "path":
        return Text("/tmp/x.png")
    if t == "string":
        return Text("abc")
    if t == "double_vector":
        return Text("0,1" if "range" in s.key else "0,0,1,1,0.5,0.5")
    if t == "int_vector":
        return Text("1")
    if t == "colormap":
        return Text("0,red,1,blue")
    if t == "transform2d":
        return Text("scale: 2")
    return None


def test_filename_overlay_text_is_managed(ctl, fake_vp):
    fake_vp.load(str(DATA / "lblock.stl"))
    o = fake_vp.engine.options
    assert o["ui.filename_info"] == "lblock.stl"
    s = ctl.by_key["ui.filename_info"]
    assert not ctl.is_changed(s) and not ctl.differs_from_f3d(s)
    ctl.apply("ui.filename_info", Text("My part"))
    assert ctl.is_changed(s) and "-Dui.filename_info=My part" in ctl.command_args()
    fake_vp.load(str(DATA / "wavy_arrays.vtk"))  # user text survives loading
    assert o["ui.filename_info"] == "My part"
    ctl.reset("ui.filename_info")
    assert o["ui.filename_info"] == "wavy_arrays.vtk"


def test_raytracing_marked_missing_in_pip_build():
    import f3d
    from threedopenview import engine as eng
    has = f3d.Engine.get_lib_info().modules.get("Raytracing", False)
    assert (eng.missing_module("render.raytracing.enable") is None) == has
    assert eng.missing_module("render.grid.enable") is None


def test_camera_index_reload_does_not_keep_view(ctl, fake_vp):
    fake_vp.load(str(DATA / "slide_anim.gltf"))
    ctl.apply("scene.camera.index", 0)
    assert fake_vp.reloads == 1 and fake_vp.kept_camera is False
    ctl.apply("model.checkerboard.enable", True)
    assert fake_vp.kept_camera is True


def test_normal_glyphs_reload_workaround(ctl, fake_vp):
    ctl.apply("model.normal_glyphs.enable", True)
    assert fake_vp.reloads == 1 and fake_vp.kept_camera is True


def test_orthographic_reset_restores_perspective(ctl, fake_vp):
    fake_vp.load(str(DATA / "lblock.stl"))
    before = fake_vp.render()
    ctl.apply("scene.camera.orthographic", True)
    assert fake_vp.render().content != before.content
    ctl.reset("scene.camera.orthographic")
    assert not fake_vp.engine.options.has_value("scene.camera.orthographic")
    assert fake_vp.render().content == before.content


def test_force_reader_only_accepts_real_readers(ctl, fake_vp):
    errors = []
    ctl.error.connect(lambda t, m: errors.append(m))
    assert ctl.apply("scene.force_reader", Text("abc")) is False and errors
    assert not fake_vp.engine.options.has_value("scene.force_reader")
    assert ctl.apply("scene.force_reader", Text("VTKLegacy"))
    assert "--force-reader=VTKLegacy" in ctl.command_args()
