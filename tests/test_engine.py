# SPDX-License-Identifier: GPL-3.0-or-later
import pytest

from threedopenview import engine


@pytest.mark.parametrize("name,up", [
    ("part.stl", "+Z"), ("PART.STEP", "+Z"), ("a.3mf", "+Z"), ("scan.ply", "+Z"),
    ("car.glb", "+Y"), ("scene.gltf", "+Y"), ("x.fbx", "+Y"), ("m.obj", "+Y"),
    (None, "+Z"),
])
def test_default_up(name, up):
    assert engine.default_up(name) == up


def test_validate_enum_and_range():
    engine.validate("render.effect.antialiasing.mode", "taa")
    with pytest.raises(engine.InvalidValue):
        engine.validate("render.effect.antialiasing.mode", "bogus")  # libf3d itself accepts this
    engine.validate("model.color.opacity", 0.5)
    with pytest.raises(engine.InvalidValue):
        engine.validate("model.color.opacity", 1.5)
    with pytest.raises(engine.InvalidValue):
        engine.validate("no.such.option", 1)


def test_version_supported():
    assert engine.check_version() is None


@pytest.mark.parametrize("name,value", [("ui.scene_hierarchy.max_width", 0.5),
                                        ("render.show_edges", 1),
                                        ("model.color.opacity", "half")])
def test_validate_rejects_wrong_type(name, value):
    with pytest.raises(engine.InvalidValue):
        engine.validate(name, value)


def test_validate_coerces_integral_float_for_int():
    assert engine.validate("render.grid.subdivisions", 4.0) == 4
    assert isinstance(engine.validate("model.color.opacity", 1), float)
