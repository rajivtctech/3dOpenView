# 3dOpenView — Specification Sheet

| | |
|---|---|
| Document | SPEC.md |
| Revision | 1.8 — M6 done, v1.0.0 (2026-12-03) |
| Date | 2026-12-03 |
| Author | Rajiv Tyagi, T&C Technology |
| Licence of the product | GNU GPL v3.0 or later |
| Status | **Agreed 2026-12-03** (O-2…O-5 accepted as proposed). Work starts at M0. |

Product name: **3dOpenView** — *a graphical front end for the F3D viewer* (O-1 resolved
2026-12-03). Folder `~/Documents/3dOpenView`; PyPI distribution `3dopenview`; Python import
package `threedopenview` (an import name cannot start with a digit). The F3D name appears only
in descriptions ("for F3D", "uses F3D"), never as part of the product name.

---

## 1. Purpose

F3D (f3d.app, BSD-3-Clause) is a fast, minimal 3D viewer that opens about 60 file formats
(glTF/GLB, STL, STEP/IGES, OBJ, PLY, FBX, 3MF, USD, VTK family, point clouds, splats …). It
does almost everything through **command-line options and keyboard shortcuts**: F3D 3.2.0
has 106 CLI options; F3D 4.0.1 has **140 CLI options** and its `libf3d` engine **98 options**
(87 CLI options map to engine options; 53 are application-level), plus a JSON config file
format. Together: **151 settings** for a user to understand. The window has no menus. Most people who
would benefit from it never get past `f3d --help`.

This project is a **desktop GUI that makes all of F3D usable without the command line**,
in the same way sslOpenCrypt does for OpenSSL and Sherpa does for Git:

- a normal application window (menus, panels, file dialogs, recent files) around a live F3D
  viewport;
- every F3D setting shown as a labelled, explained control, grouped by task, with sensible
  defaults;
- **every change shows the equivalent `f3d` command**, so users learn the CLI as they go and
  can copy it into scripts;
- usable from beginner (open a file, spin it, take a picture) to expert (all options, config
  files, batch rendering, reader options, plugins).

## 2. Users

| Level | Who | What they need |
|---|---|---|
| Beginner | Students, makers, clients receiving a model | Open, orbit, measure-free viewing, screenshot. No jargon. |
| Regular | Engineers, 3D-print users, CAD reviewers | Lighting, materials, edges, grid/axes, camera views, render to PNG. |
| Expert | Visualisation, scientific and pipeline users | Every option, scalar colouring, animation, HDRI, config files, batch, CLI export. |

The GUI has a **level selector** (Basic / Standard / Expert) that hides or shows controls.
It never hides what the viewport is currently using: a non-default option set at a higher
level stays visible, marked.

## 3. Scope

### 3.1 In scope (v1.0)

**F-1 Viewport.** F3D's own renderer embedded in the main window (via the official `f3d`
Python bindings, `libf3d` 4.x), with F3D's mouse/keyboard interaction unchanged.

**F-2 Open files.** File > Open, drag-and-drop, recent files, command-line file arguments,
multi-file groups (F3D's `--multi-file-mode`). Format list taken from F3D's reader list at
run time, never hard-coded.

**F-2a Up direction.** Files open **Z-up** (CAD, 3D-printing and engineering convention),
except formats whose specification or usual exporters are Y-up — glTF/GLB, USD, FBX, VRM,
VRML/X3D, COLLADA, OBJ — which open Y-up (F3D's own default is Y-up for everything). An
always-visible **Up** selector (±X/±Y/±Z) changes it live, and the choice shows in the
command bar as `--up=…`. Agreed 2026-12-03 after the M0 hands-on test.

**F-3 Settings panels.** All F3D options, grouped as F3D groups them and reworded by task:

| Panel | F3D groups covered |
|---|---|
| View | Camera (9), Window (9) |
| Look | General display (grid, axes, edges, FPS …), Material (22) |
| Lighting & Effects | PostFX (6), HDRI/skybox, tone mapping, AO, anti-aliasing |
| Data colouring | Scientific visualisation (11) |
| Animation | animation index, speed, time, camera from file |
| Files & Readers | applicative options (21), reader options, force reader, plugins |
| Advanced | every remaining `libf3d` option, as a searchable raw table |

Each control has a one-line label, a tooltip, and a longer help text (help catalogue, §5.3).

**F-4 Command line, both ways.** A command bar shows the full `f3d …` command for the
current state, updated live, with a Copy button. Pasting an `f3d` command into it loads that
state into the GUI (unknown options are reported, not silently dropped).

**F-5 Config files.** Read, edit and save F3D JSON config files (including per-file-pattern
blocks). Show which config file F3D would load and where. Option to ignore config
(`--no-config`).

**F-6 Render to image.** Save the viewport to PNG at a chosen resolution, with or without
background. Camera presets (front/back/left/right/top/bottom/isometric).

**F-7 Batch render.** Pick a folder or a list of models, apply the current settings, render
one PNG per model (thumbnails, catalogues). Optional turntable: N images around the model.
Runs without blocking the UI, can be cancelled.

**F-8 Presets.** Save and recall named setting sets ("CAD review", "3D-print check",
"Presentation"). Stored as F3D config JSON, so they also work with the plain CLI.

**F-9 Information.** Model info (file, reader used, points, cells, bounds, arrays,
animations) and an F3D log pane (warnings and errors from the engine, in plain words where
possible).

**F-10 Help.** Welcome screen with a sample model, Help menu, keyboard-shortcut sheet
generated from F3D's own binding list, link to the User Guide.

**F-11 Self-test.** `--self-test` and `--version` switches on the GUI executable
(Sherpa pattern) for support and CI.

**F-12 Default viewer** (added 2026-12-03 at Rajiv's request). 3dOpenView can be set up as
the viewer that opens 3D files on double-click, per user, without administrator rights:
*Settings › Default 3D Viewer…* (choose file types) and `--register-viewer [--set-default]`
/ `--unregister-viewer` (used by the Linux `install.sh`). The file types come from F3D's own
readers (picture formats and over-generic extensions such as `.bin` excluded).
- *Linux:* desktop entry with the MIME types, icons, MIME definitions for formats the system
  does not know, `xdg-mime default`. A type the system already knows as 3D is used as is;
  an extension the system uses for something else (`.3ds` Nintendo ROMs, `.abc` music) is
  left alone unless the user ticks it (`.obj` is ticked by default: shared-mime-info calls it
  a TGIF drawing).
- *Windows:* per-user ProgID, *Open with* entries and a registered application with
  capabilities. Windows 10/11 do not let a program make itself the default silently, so
  "set default" opens *Settings › Default apps* at 3dOpenView for the user to confirm.

### 3.2 Out of scope (v1.0)

- Editing geometry, conversion between formats, measuring tools (F3D does not provide
  them; we do not add a CAD kernel).
- macOS packages (code stays portable; no build or test commitment).
- Translations (strings are kept in catalogues so they can be added later).
- Changes to F3D itself. If F3D lacks something, we file it upstream; we do not fork.

## 4. Platforms and environment

| Item | Requirement |
|---|---|
| OS | Linux x86-64 (Ubuntu 24.04 / 26.04 tested), Windows 10/11 x64 |
| Python | 3.12 or newer (3.11 excluded: PySide6 6.12 abort seen on Sherpa) |
| GUI toolkit | PySide6 (Qt 6, LGPL v3 — compatible with GPL v3) |
| F3D engine | `f3d` from PyPI, bundles VTK. **Minimum 4.0.1** (fixed at M0; the version all three platforms passed on). |
| Graphics | OpenGL 3.2 core or better (M0 ran on 4.6 Mesa Intel and 4.3 VMware SVGA3D). Software fallback: report clearly, do not crash. |
| Display | Linux on Wayland and X11 (Plasma 6 on this laptop is Wayland) |

**Version note.** The system `f3d` on this laptop is 3.2.0 (Ubuntu package); the PyPI engine
is 4.0.1. The GUI's own viewport uses the bundled engine. The command bar (F-4) emits
commands for the **engine version in use**, and warns if a system `f3d` of a different
major version is on PATH, since option names changed between 3.x and 4.x.

## 5. Design rules

### 5.1 Single source of truth for options

The option catalogue is **generated from F3D at build time and checked at run time**
(`engine.options` keys, types and defaults, reader options, binding list). Our help
catalogue only adds wording. A test fails if F3D has an option with no help entry, or we
have help for an option F3D no longer has. This keeps the GUI correct as F3D changes.

### 5.2 Every action has a command equivalent

No GUI-only setting. Anything the user can set, the command bar can express, and anything
the command bar accepts the GUI can show. Settings the CLI cannot express (window layout,
level, recent files) are GUI preferences, stored separately.

The command reproduces what the user sees, so it is written against **F3D's** defaults, not
3dOpenView's: a fresh window shows `f3d --anti-aliasing=fxaa --axis --grid --up=+Z <file>`,
because 3dOpenView starts with axes, grid, FXAA and the file's natural up. "Reset" on a
setting returns to 3dOpenView's starting value (`engine.APP_DEFAULTS`; for Up, the file's
default), and the • marker shows a difference from that starting value (decided at M2).

A command typed or pasted into the bar is read by F3D's rules (`cmdline.py`; checked
against the f3d program for `--up -Y`, grouped short flags, implicit values) and loaded **on
top of F3D's defaults**, so the view is what that command would show. Every part that
cannot be used (unknown option, bad value, action flags such as `--version`) is listed in
one message; the rest is applied (decided at M3).

Settings files and presets follow F3D's config format and are applied on top of F3D's
defaults too, as `f3d --config=<file>` would, with two exceptions: the Up direction is kept
unless the file sets one (F-2a), and a preset keeps the camera and other model-specific
settings (`config.NOT_IN_PRESETS`), which presets never save. Two points are our reading
where F3D's docs are unclear, to be confirmed against an f3d 4.x program: a JSON `true` for
an option with an implicit value means that value (`"anti-aliasing": true` = fxaa, as in
F3D's own example); a glob without '/' is matched against the file name (decided at M3).

Named camera views are defined from the model's up direction so that **front is F3D's own
initial view** (`f3d --up=+Z` looks along +Y, `--up=+Y` along −Z); back/left/right/top/
bottom follow, and isometric looks from front-right-top. A turntable swings the camera
around the model's up axis (not the camera's view-up, which tilts in isometric views) — the
model spins on its base (decided at M4). Batch images use the main window's current look;
per-file things (Up, file name text, camera) are set per model.

### 5.3 Help catalogue

`threedopenview/help/en/<panel>.toml`: per setting — label, one-line tip, level, group, and
long help. Plain English, no jargon in Basic level. Long help is **required at Basic level**;
at Standard and Expert the help dialog shows F3D's own reference description (bundled
docs, BSD-3, attributed) beneath our tip, and our own long help is added where users need it
(decided at M1). Keys are libf3d option names, or CLI flags for application-level options.

The generator (`tools/gen_catalogue.py`) joins the engine's run-time metadata with F3D's
docs for the same release (`third_party/f3d-docs-v<ver>/`): enum values, "on load" flags and
CLI spellings come from the docs. Mistakes in F3D's docs are corrected only through an
explicit `DOC_ERRATA` table, never silently, and reported upstream.

### 5.4 Never lose the user's work

Presets and config edits are written atomically with a backup of the previous file.
Batch output never overwrites existing images unless the user ticks "overwrite".

### 5.5 Never touch F3D's OpenGL state

Our code never changes OpenGL state around F3D's rendering (VTK caches GL state; M0 showed
that changing it corrupts the picture). Problems are solved at the Qt level (surface and
framebuffer formats) or through libf3d's own API. Engine calls that may render (loading
a file, camera resets) run only inside `paintGL`, queued by the viewport (`_defer`); calling
them from elsewhere, even after `makeCurrent()`, corrupts VTK's framebuffer state (M1).
Signals raised by engine work inside `paintGL`/`initializeGL` are delivered only after the
GL callback returns (`_emit_later`): a handler that opens a modal dialog would otherwise run
a nested event loop mid-frame and re-enter F3D, corrupting the view (found at M2).

### 5.7 Known libf3d 4.0.1 behaviours and how 3dOpenView handles them

Found by the M0 spike and the M2 visual check (`tools/visual_check.py`); to be reported to
F3D (with your approval) and dropped when fixed upstream. Plain-libf3d reproducers are in
`upstream/f3d_checks.py`; `upstream/FINDINGS.md` gives each one's status against F3D master
(checked 2026-12-03 at master 4faa5d2: every bug below is still present there). F3D's AI
policy means reports are written and filed by Rajiv, not by an AI tool.

| Behaviour | Handling |
|---|---|
| A purely horizontal orbit renders a stale view (3.4.1–4.0.1). | Nudge and restore the camera position each frame it moved (M0). |
| External context draws a transparent background. | Qt framebuffer texture format GL_RGB8 (M0). |
| Unsetting an optional model option (colour, opacity, material …) leaves the last value on screen. | Reload the file, keeping the user's camera. |
| Unsetting `scene.camera.orthographic` leaves the camera orthographic. | Draw one frame with `false`, then unset (`engine.UNSET_VIA`). |
| With the grid on, live changes to normal glyphs do not show (seen in our Qt-hosted view; not reproduced in plain offscreen libf3d). | Reload, keeping the camera (`engine.RELOAD_TO_APPLY`). |
| Changing `scene.up_direction` with `reset_to_bounds()` keeps the old view direction. | Up changes reload the file with F3D's own initial camera, as `f3d --up=… file`. |
| `render.grid.absolute` cannot be switched back off in a running engine (not even by a reload). | Known issue; small effect (grid stays at the origin). Upstream report. |
| Documenting key bindings before the engine's first render segfaults (narrowed down at M4; after any render it works). | Shortcut list only offered once a model is loaded. |
| `get_enum_domain()` raises `std::bad_alloc` (Python binding). | Enum values come from F3D's documentation (`tools/gen_catalogue.py`). |
| `ui.filename_info` is empty unless the host fills it (the f3d program does). | Filled with the file name on load; user text kept; not written into the command. |
| A forced reader that cannot read the file raises on load and leaves an empty scene. | Force reader limited to the reader names of this build; load errors and empty loads reported. |
| The PyPI build has no Raytracing module. | `render.raytracing.*` shown greyed out with the reason. |
| Option setters do not validate type, enum or range. | `engine.validate()` checks all three before setting. |

### 5.6 Responsiveness

Opening a file and batch rendering run off the UI thread. Target: UI never frozen for
more than 100 ms by our code; a large model may take as long as F3D takes, with a
progress indicator and Cancel.

*Status at M5:* loading shows a busy cursor and "Opening…" before F3D takes the thread;
a large model still freezes the window while F3D reads it. libf3d loads in the GL thread
and offers no cancellable background load, so this stays a known limitation for v1.0
(listed in the User Guide).

*Status at M4:* met for rendering to files: Save Image and Batch Render run in a separate
worker process (`3dopenview --batch-worker JOB`) with its own offscreen F3D engine, report
progress line by line, and Cancel ends the process (a half-written image never keeps its
real name: `.part` then rename, leftovers removed). The on-screen view is not touched.

*Status at M2:* not met yet for loading. libf3d loads inside `paintGL` on the GUI thread
(it needs the GL context, §5.5), so a large model freezes the window while it loads. Open
for M5: F3D's own loader progress bar (`ui.loader_progress`) as the minimum, and whether a
load can be prepared off-thread.

## 6. Architecture (outline — detailed design follows agreement)

```
 PySide6 main window
 ├── Viewport widget  ── QOpenGLWidget + f3d.Engine.create_external()
 ├── Settings panels  ── generated from OptionCatalogue + help TOML
 ├── Command bar      ── CommandModel  ⇄  f3d argv  (parse + emit)
 ├── Config editor    ── F3D JSON config read/write
 ├── Batch runner     ── worker process, offscreen engine, one PNG per model
 └── Info / log panes ── engine scene info, libf3d log callback
```

The engine is reached through one adapter module (`threedopenview/engine.py`), so a future switch
to driving the `f3d` executable instead (or alongside) touches one place.

## 7. Deliverables

1. This specification, kept current.
2. Source repository (GPL v3, `LICENSE`, `README.md`, `CHANGELOG.md`).
3. Automated tests: catalogue coverage, command parse/emit round-trip, config round-trip,
   offscreen render smoke test, batch run. CI on Linux and Windows.
4. Release builds: Linux tar.gz (or AppImage — O-4), Windows zip, built by CI on tags.
5. **User Guide** (verbose, beginner → expert): what F3D and this GUI are, installing, first
   model, everyday viewing, every panel, command bar, config files, presets, batch,
   troubleshooting (graphics drivers, Wayland, unsupported files), full option reference
   generated from the catalogue. Markdown → HTML + PDF (A4, A5, B5 as for Sherpa).

**Costing sheets: not produced.** This is an internal open-source project with no customer
or quotation, so the costing-sheet rule is waived (as for Sherpa and DigiPotLab).

## 8. Milestones

| M | Content | Exit check |
|---|---|---|
| M0 | Spike: F3D viewport inside a PySide6 window on Linux Wayland, X11 and Windows. Fix minimum `f3d` version. | Model shown, orbit works, on all three. **DONE 2026-12-03** — see `spike/M0_RESULTS.md`. |
| M1 | App shell, option catalogue generator, help catalogue + coverage test, level selector. | Every F3D option listed with help; tests green. **DONE 2026-12-03** — 151 settings (11 Basic / 57 Standard / 83 Expert), 33 tests green. |
| M2 | Open files, settings panels F-3 live, info and log panes. | Changing any control changes the viewport. **DONE 2026-12-03** — `tools/visual_check.py` on Wayland: 79 of 98 options change the view; the other 19 are listed with the reason (13 have no still-picture effect, e.g. mouse behaviour; 3 need data the test models lack; 3 need a module the PyPI build lacks). Live CLI-only settings (camera, animation time, frame rate, watch, plugins, file groups, info actions) covered by unit tests; 77 tests green. |
| M3 | Command bar both ways (F-4), config files (F-5), presets (F-8). | Round-trip tests: GUI → command → GUI identical. **DONE 2026-12-03** — round trip identical (command, every engine value, CLI-only state) for each of the 151 settings on its own (except `--load-plugins`, which needs a real plugin; -D/-R are understood only in pasted commands) and for a combined state; settings file save → reset → load identical. Settings menu: load/save/edit settings files, where f3d looks, 3 built-in presets + own presets. 252 tests green. |
| M4 | Render to image (F-6), batch + turntable (F-7). | 50-model batch completes, cancellable. **DONE 2026-12-03** — 50-model batch (4 formats) completes in 3.6 s at 200×150 with progress for every model; cancel after 3 models stops within 3 s, no partial images (`tests/test_batch.py`). File → Save Image (any size up to 16384 px, current camera or front/back/left/right/top/bottom/isometric, transparent background) and File → Batch Render (folder or list, per-file or forced Up, turntable N images around the model's up axis, skip existing); View → Camera views for the live view. 268 tests green. |
| M5 | Welcome, help, shortcuts sheet, self-test, packaging, CI release builds. | Clean install on Windows 11 VM and Linux. **Linux DONE 2026-12-03:** PyInstaller folder build (442 MB, tar.gz 157 MB) installed in a bare Ubuntu 26.04 container with `install.sh --default`: self-test PASS on Mesa llvmpipe, `xdg-mime` default for model/stl = 3dopenview.desktop, uninstall clean. Welcome screen with sample model, Help (User Guide F1, shortcut sheet from F3D's bindings and mouse docs, Report a Problem, About), `--self-test` (8 checks), icon, F-12 default viewer. 278 tests. **Windows DONE 2026-12-03:** the CI-built zip (81 MB) unzipped on the Windows 11 Pro 25H2 VM: self-test PASS (VMware SVGA3D, OpenGL 4.3); `--register-viewer` wrote the ProgID, *Open with* entries, capabilities and RegisteredApplications under HKCU; `--unregister-viewer` removed them; `--set-default` opened *Settings › Default apps › 3dOpenView* listing the 3D types. CI: tests on Linux + Windows (Python 3.12, 3.13), release builds self-tested on both. **M5 DONE.** |
| M6 | User Guide complete, v1.0 release. | Guide covers every panel and option. **DONE 2026-12-03:** `docs/user-guide/USER_GUIDE.md` (34 chapters, 4 parts) → HTML + PDF A4 (61 pp), A5, B5 via `build_guide.sh`. Reference chapters (all 151 settings, F3D keys and mouse, 59 readers, command-line switches, presets) generated by `docs/tools/gen_reference.py`; `tests/test_guide.py` fails if they drift, a picture is missing or unused, or a panel or setting is not covered. 31 pictures made offscreen from the real program by `docs/tools/make_screenshots.py` (local paths scrubbed). Found and fixed on the way: setting rows clipped at the default panel width (titles and footers now wrap), milestone tags in UI text, Quit had no shortcut on Windows, Windows *Remove* deleted the program's preferences key. HTML guide ships in the builds (Help › User Guide offline), PDFs attached to releases. v1.0.0. |

## 9. Open questions

| # | Question | Proposal |
|---|---|---|
| O-1 | Product name. | **Resolved 2026-12-03: 3dOpenView.** Checked free on PyPI and GitHub that day ("OpenView3D" was rejected: an unrelated Qt 3D viewer of that name exists on GitHub). Tell the F3D maintainers about the project before v1.0. |
| O-2 | Engine: embed `libf3d` (live viewport inside our window) or drive the `f3d` executable (separate F3D window, GUI is only a launcher/command builder). | **Agreed: embed.** It is what makes it a real application. Command bar still gives the CLI. Fallback to the launcher approach only if M0 fails on a platform. |
| O-3 | Public GitHub repo from the start (as Sherpa, sslOpenCrypt), or local until v0.1? | **Agreed:** local until M1 passes, then public under rajivtctech. **Nothing is pushed without your go-ahead.** |
| O-4 | Linux package format: tar.gz (Sherpa), AppImage (sslOpenCrypt), or both? | **Agreed:** tar.gz first; AppImage at M5 if PyInstaller cooperates. *M5:* tar.gz with `install.sh`/`uninstall.sh`; AppImage deferred (the folder build and per-user registration already cover install and default viewer; an AppImage would need its own registration path). Builds are PyInstaller *folder* builds, not single files, because the batch worker starts a second copy of the program. |
| O-5 | Also support older system F3D 3.x CLI syntax in the command bar? | **Agreed:** no — target the bundled 4.x engine only; warn about mismatch (§4). |
