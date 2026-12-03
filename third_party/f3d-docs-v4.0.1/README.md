# F3D documentation, v4.0.1 (third-party)

Unmodified copies of F3D's own documentation at tag `v4.0.1`
(https://github.com/f3d-app/f3d/tree/v4.0.1/doc), licensed under the BSD 3-Clause
License — see `LICENSE.md` in this folder.

3dOpenView uses them at build time only (`tools/gen_catalogue.py`) for facts the engine
does not expose at run time: enum values, "on load" flags, command-line spellings and the
command-line-only options. F3D's reference descriptions are shown in 3dOpenView's help
dialog, attributed as "From the F3D documentation (BSD-3-Clause)".

Known errata in these docs, corrected explicitly in `DOC_ERRATA` in the generator:
`render.axes_grid` is `render.axes_grid.enable` in the engine; `scene.animation.time` is not
an engine option; the entries for `model.normal_glyphs.enable`, `model.normal_glyphs.scale`
and `ui.filename` lack their `CLI:` lines.
