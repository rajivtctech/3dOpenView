# Changelog

## 1.0.0 — 2026-12-03

First release.

- **Viewing**: F3D 4.0.1 drawn live inside a Qt window on Linux (X11 and Wayland) and
  Windows. Opens every format the F3D build reads (59 readers, 74 extensions). Files open
  Z-up, or Y-up for glTF/GLB, USD, FBX, VRM, VRML/X3D, COLLADA and OBJ, with a live Up
  selector. Several files are shown one at a time, all together or by folder.
- **Settings**: all 151 F3D settings as labelled controls with one-line and long help, in
  seven panels and three levels (Basic, Standard, Expert), with search. F3D's own keys and
  the panels always agree.
- **Command bar**, both ways: always shows the `f3d` command for the current view; a
  pasted command is loaded, and anything unused is reported.
- **Settings files and presets** in F3D's own JSON format, with an editor for blocks,
  match rules and key bindings; three built-in presets; files written atomically with a
  `.bak` copy.
- **Save Image** at any size, with named camera views and a transparent background.
  **Batch Render** of many models, and turntables, in a separate process that can be
  cancelled.
- **Model information** and the **F3D log**.
- **Welcome screen** with a sample model, keyboard and mouse sheet, Report a Problem,
  `--self-test`.
- **Default 3D viewer**: per-user file associations on Linux (set directly) and Windows
  (registered, then confirmed in Settings).
- **Builds**: Windows zip and Linux tar.gz (`install.sh`, `uninstall.sh`), made and
  self-tested by CI.
- **User Guide**, beginner to expert, as HTML (inside the program, F1) and PDF in A4, A5
  and B5.
