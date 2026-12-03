# SPDX-License-Identifier: GPL-3.0-or-later
"""Plain-libf3d reproducers (no Qt) for the F3D behaviours in SPEC §5.7.

Each check renders offscreen and compares the picture with a fresh engine that was set up
directly in the expected state. Run every check in its own process, because some crash:

    python f3d_checks.py MODEL                 # all checks, one subprocess each
    python f3d_checks.py MODEL --only NAME     # one check, in this process

MODEL needs point normals (for the normal-glyph check); tests/data/wavy_arrays.vtk has them.
Output: one line per check — OK (behaves as expected), BUG (differs) or CRASH.
"""
import subprocess
import sys

import f3d

W, H = 400, 300


def new_engine(model=None, **opts):
    e = f3d.Engine.create(True)
    e.window.size = (W, H)
    for k, v in opts.items():
        e.options[k.replace("__", ".")] = v
    if model:
        e.scene.add(model)
    e.window.render()
    return e


def pixels(e):
    return bytes(e.window.render_to_image().content)


def same_picture(a, b, cam_from=None):
    """True when engine b, given a's camera, draws what a draws (≤0.5 % pixels differ)."""
    if cam_from is not False:
        b.window.camera.state = a.window.camera.state
    pa, pb = pixels(a), pixels(b)
    if len(pa) != len(pb):
        return False
    diff = sum(1 for i in range(0, len(pa), 3) if abs(pa[i] - pb[i]) + abs(pa[i + 1] - pb[i + 1])
               + abs(pa[i + 2] - pb[i + 2]) > 24)
    return diff / (len(pa) / 3) <= 0.005


# --- checks: return (ok, detail) -------------------------------------------------------------

def horizontal_orbit(model):
    """A purely horizontal mouse orbit moves the camera, but the next render shows the old view."""
    e = new_engine(model)
    it = e.interactor
    it.trigger_mouse_position(200, 150)
    it.trigger_mouse_button(it.InputAction.PRESS, it.MouseButton.LEFT)
    for i in range(1, 21):
        it.trigger_mouse_position(200 + 5 * i, 150)
        it.trigger_event_loop(0.016)
    it.trigger_mouse_button(it.InputAction.RELEASE, it.MouseButton.LEFT)
    it.trigger_event_loop(0.016)
    e.window.render()
    return same_picture(e, new_engine(model)), "render after the drag vs. same camera set by API"


def unset_model_color(model):
    """Removing an optional option (model.color.rgb) leaves the old colour on screen."""
    e = new_engine(model)
    e.options["model.color.rgb"] = [1.0, 0.0, 0.0]
    e.window.render()
    e.options.reset("model.color.rgb")
    e.window.render()
    return same_picture(e, new_engine(model)), "after options.reset vs. never set"


def unset_orthographic(model):
    """Removing scene.camera.orthographic after setting it true leaves the camera orthographic."""
    e = new_engine(model)
    e.options["scene.camera.orthographic"] = True
    e.window.render()
    e.options.reset("scene.camera.orthographic")
    e.window.render()
    return same_picture(e, new_engine(model)), "after options.reset vs. never set"


def normal_glyphs_with_grid(model):
    """With the grid on, turning normal glyphs on in a running engine does not show them.
    Seen in 3dOpenView (Qt external context) at M2; NOT reproduced in plain offscreen
    libf3d (also tried scale change, off, with the axis) — not an upstream report yet."""
    e = new_engine(model, render__grid__enable=True)
    e.options["model.normal_glyphs.enable"] = True
    e.window.render()
    ref = new_engine(None, render__grid__enable=True, model__normal_glyphs__enable=True)
    ref.scene.add(model)
    return same_picture(e, ref), "set while running vs. set before loading"


def grid_absolute_off(model):
    """render.grid.absolute cannot be switched off again in a running engine."""
    e = new_engine(model, render__grid__enable=True)
    e.options["render.grid.absolute"] = True
    e.window.render()
    e.options["render.grid.absolute"] = False
    e.window.render()
    return same_picture(e, new_engine(model, render__grid__enable=True)), \
        "absolute on → off vs. never on"


def up_direction_reset_camera(model):
    """Changing scene.up_direction then camera.reset_to_bounds() keeps the old view direction
    (f3d --up=+Z file looks along +Y; this looks along -Z). May be intended — a question."""
    e = new_engine(model)
    e.options["scene.up_direction"] = [0.0, 0.0, 1.0]
    e.window.camera.reset_to_bounds()
    e.window.render()
    ref = new_engine(model, scene__up_direction=[0.0, 0.0, 1.0])
    return same_picture(e, ref, cam_from=False), "changed + reset_to_bounds vs. set before load"


def binding_docs_before_first_render(_model):
    """get_binding_documentation for every binding before the engine has rendered once
    segfaults (after any render it works, even with an empty scene)."""
    e = f3d.Engine.create(True)
    it = e.interactor
    n = 0
    for g in it.get_bind_groups():
        for b in it.get_binds_for_group(g):
            it.get_binding_documentation(b)
            n += 1
    return True, f"{n} bindings documented"


def enum_domain(_model):
    """options.get_enum_domain on an enum option."""
    o = f3d.Engine.create(True).options
    names = [n for n in o.get_all_names()
             if o.has_domain(n) and o.get_domain_style(n) == o.DomainStyle.ENUM]
    if not names:
        return True, "no enum options to try"
    return True, f"{names[0]}: {o.get_enum_domain(names[0])}"


def setter_validation(_model):
    """Out-of-range and out-of-enum values are accepted by the option setters. May be a
    design choice — a question."""
    o = f3d.Engine.create(True).options
    bad = []
    for name, value in (("model.color.opacity", 2.0),
                        ("render.effect.antialiasing.mode", "nonsense")):
        try:
            o[name] = value
            bad.append(f"{name}={value!r} accepted")
        except Exception as exc:  # noqa: BLE001 — any refusal counts as validation
            pass
    return not bad, "; ".join(bad) or "both refused"


CHECKS = [horizontal_orbit, unset_model_color, unset_orthographic, normal_glyphs_with_grid,
          grid_absolute_off, up_direction_reset_camera, binding_docs_before_first_render, enum_domain,
          setter_validation]


def main(argv):
    model = argv[1]
    if "--only" in argv:
        fn = {c.__name__: c for c in CHECKS}[argv[argv.index("--only") + 1]]
        ok, detail = fn(model)
        print(f"{'OK ' if ok else 'BUG'} {fn.__name__}: {detail}")
        return 0
    print(f"libf3d {f3d.__version__} ({'local build' if 'site-packages' not in f3d.__file__ else 'PyPI wheel'})")
    for c in CHECKS:
        r = subprocess.run([sys.executable, __file__, model, "--only", c.__name__],
                           capture_output=True, text=True, timeout=120)
        line = next((ln for ln in r.stdout.splitlines() if ln[:3] in ("OK ", "BUG")), None)
        if line is None:
            err = (r.stderr.strip().splitlines() or ["(no output)"])[-1]
            line = f"CRASH {c.__name__}: exit {r.returncode}; {err[:150]}"
        print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
