# F3D behaviours found while building 3dOpenView — fact sheet

Facts to write upstream reports from, in the reporter's own words. F3D's AI policy
(`AI_POLICY.md`) does not accept AI-written issue or PR text, nor agentic-AI submissions;
this sheet is a list of facts, not a draft. Disclose in any report that an AI tool helped
find or reproduce the behaviour (the policy asks for that disclosure).

Checked 2026-12-03 with `upstream/f3d_checks.py` (plain libf3d Python, offscreen, no Qt):

- **4.0.1**, PyPI wheel — `results-4.0.1-pip.txt`
- **master 4faa5d2** (2026-12-02), built locally against VTK 9.7.2 — `results-master-4faa5d2.txt`

Run one check: `python upstream/f3d_checks.py tests/data/wavy_arrays.vtk --only NAME`.

## Bugs (present in 4.0.1 and in master)

| # | Check | What happens | Expected | Master |
|---|---|---|---|---|
| 1 | `horizontal_orbit` | A purely horizontal mouse drag (injected with `interactor.trigger_mouse_*`, then `trigger_event_loop`) moves the camera, but the next render still shows the old viewpoint. Seen in 3.4.1, 4.0.0 and 4.0.1. | Render matches the new camera state. | still there |
| 2 | `unset_model_color` | `options["model.color.rgb"] = red`, render, `options.reset("model.color.rgb")`, render: the model stays red. Same for other optional model options (opacity, material). | Picture as if never set. | still there |
| 3 | `unset_orthographic` | `scene.camera.orthographic = True`, render, `options.reset(...)`, render: camera stays orthographic. | Perspective again. | still there |
| 4 | `grid_absolute_off` | `render.grid.absolute` True, render, then False, render: grid stays at the origin. A scene reload does not undo it either. | Grid back under the model. | still there |
| 5 | `binding_docs_before_first_render` | `interactor.get_binding_documentation(b)` for each binding on an engine that has **not rendered yet** → segmentation fault. After any render it works, even with an empty scene. | Documentation, or an exception. | still there |
| 6 | `enum_domain` | `options.get_enum_domain(name)` on any enum option (e.g. `render.effect.antialiasing.mode`) → `MemoryError: std::bad_alloc` (Python binding). | The list of allowed values. | still there |

## Questions (may be intended)

| # | Check | Observation | Master |
|---|---|---|---|
| 7 | `up_direction_reset_camera` | Changing `scene.up_direction` after loading, then `camera.reset_to_bounds()`, keeps the old viewing direction; `f3d --up=+Z file` looks along +Y. Is a reload the intended way to apply a new up? | same |
| 8 | `setter_validation` | Option setters accept out-of-range (`model.color.opacity = 2.0`) and out-of-enum (`antialiasing.mode = "nonsense"`) values without error. | same |

## Documentation (libf3d `03-OPTIONS.md`)

| Doc says | Engine has | Master |
|---|---|---|
| `render.axes_grid` | `render.axes_grid.enable` | still wrong |
| `scene.animation.time` listed as an option | no such option (the app handles `--animation-time`) | still listed |
| `ui.filename` entry, no CLI line | CLI `-n`, `--filename` | still missing |
| `model.normal_glyphs.enable/scale`, no CLI line | `--normal-glyphs`, `--normal-glyphs-scale` | **fixed** |

## Not reportable yet

- *Normal glyphs with the grid on do not update live* (seen in 3dOpenView at M2): not
  reproduced in plain offscreen libf3d, so it may come from our Qt external-context setup.
- *Transparent background in an external GL context*: host-side (fixed in 3dOpenView with a
  GL_RGB8 framebuffer), not an F3D bug.

## Build used for the master check

A separate build folder: F3D master shallow clone, minimal VTK 9.7.2 (only F3D's modules,
installed to `vtk-install/`), F3D built with `F3D_BINDINGS_PYTHON=ON`,
`F3D_PLUGIN_BUILD_HDF=OFF`. Nothing installed system-wide. Run with
`PYTHONPATH=f3d-build LD_LIBRARY_PATH=f3d-build/lib:vtk-install/lib venv/bin/python …`.
