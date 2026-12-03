# SPDX-License-Identifier: GPL-3.0-or-later
"""Applies setting changes to the engine and keeps the state the command bar shows.

- libf3d options live in the engine; we read them back from it, so F3D's own keyboard
  shortcuts (E, G …) and the panels never disagree.
- CLI-only settings are stored here. Some act live (camera placement, animation time,
  file watching, plugins, log detail, info actions); the rest are "command only": they go
  into the f3d command and matter when f3d runs or an image is saved (M4).
"""
from __future__ import annotations

import math
import shlex
from pathlib import Path

import f3d
from PySide6.QtCore import QFileSystemWatcher, QObject, QTimer, Signal

from . import catalogue
from . import engine as eng
from .controls import UNSET, Text
from .values import format_value, quote_for_command

# CLI-only settings that act live in 3dOpenView, by kind.
CAMERA_KEYS = ("--camera-position", "--camera-focal-point", "--camera-view-up",
               "--camera-view-angle", "--camera-direction", "--camera-zoom-factor",
               "--camera-azimuth-angle", "--camera-elevation-angle")
ACTION_KEYS = ("--input", "--help", "--version", "--list-readers", "--list-bindings",
               "--list-rendering-backends", "--scan-plugins", "--list-video-encoders")
LIVE_KEYS = set(CAMERA_KEYS) | {
    "--animation-time", "--frame-rate", "--watch", "--max-size", "--multi-file-mode",
    "--multi-file-regex", "--recursive-dir-add", "--remove-empty-file-groups",
    "--load-plugins", "--plugins-path", "--verbose"}

# Command-only settings: where they take effect (shown in the panel row).
COMMAND_ONLY_WHERE = {
    "--output": "Save image (M4)", "--no-background": "Save image (M4)",
    "--resolution": "Save image (M4)", "--screenshot-filename": "the f3d window (F12)",
    "--output-video": "f3d command", "--video-encoder": "f3d command",
    "--video-bitrate": "f3d command", "--video-low-latency": "f3d command",
    "--config": "Settings files (M3)", "--no-config": "Settings files (M3)",
    "--load-statefile": "Settings files (M3)", "--save-statefile": "Settings files (M3)",
    "--statefile-filename": "Settings files (M3)", "--no-cache": "f3d command",
    "--position": "the f3d window", "--rendering-backend": "f3d command",
    "--define": "f3d command", "--reset": "f3d command", "--no-render": "f3d command",
    "--command-script": "f3d command", "--reference": "f3d command",
    "--reference-threshold": "f3d command", "--interaction-test-record": "f3d command",
    "--interaction-test-play": "f3d command", "--colormap-file": "f3d command",
    "--volume-opacity-file": "f3d command",
}


SPECIAL_KEYS = ("--define", "--reset")


def setting_mode(s: catalogue.Setting) -> str:
    """'engine', 'live', 'action', 'command' or 'special' — how a change takes effect."""
    if s.libf3d:
        return "engine"
    if s.key in SPECIAL_KEYS:
        return "special"
    if s.key in ACTION_KEYS:
        return "action"
    if s.key in LIVE_KEYS:
        return "live"
    return "command"


def _same(a, b) -> bool:
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        try:
            return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-9)
        except (TypeError, ValueError):
            return False
    return a == b


def parse_numbers(text: str, n: int | None = None) -> list[float]:
    vals = [float(v) for v in text.replace(";", ",").split(",") if v.strip()]
    if n is not None and len(vals) != n:
        raise ValueError(f"expected {n} numbers, got {len(vals)}")
    return vals


def parse_direction(text: str) -> list[float]:
    t = text.strip().upper().replace(" ", "")
    if t and all(c in "+-XYZ" for c in t):
        vec, sign = [0.0, 0.0, 0.0], 1.0
        for c in t:
            if c in "+-":
                sign = 1.0 if c == "+" else -1.0
            else:
                vec["XYZ".index(c)] = sign
                sign = 1.0
        if any(vec):
            return vec
    return parse_numbers(text, 3)


def resolve_input(name: str, also: str | None = None) -> str:
    """A file named in a command: relative to the working folder, as f3d does; if it is
    not there but is next to the open file (`also`), that one."""
    p = Path(name).expanduser()
    if p.is_absolute():
        return str(p)
    here = Path.cwd() / p
    if not here.exists() and also and (Path(also) / p).exists():
        return str(Path(also) / p)
    return str(here)


class Controller(QObject):
    changed = Signal()                  # any state change: refresh rows + command bar
    message = Signal(str)               # short status-bar message
    error = Signal(str, str)            # title, text
    infoRequested = Signal(str, str)    # title, html (action settings)
    openRequested = Signal()            # --input action
    logLevelChanged = Signal(str)

    def __init__(self, viewport, parent=None):
        super().__init__(parent)
        self.vp = viewport
        self.cli: dict[str, object] = {}       # CLI-only settings the user set
        self._batch: dict | None = None        # set while applying many values at once
        self.by_key = {s.key: s for s in catalogue.settings()}
        self.watcher = QFileSystemWatcher(self)
        self.watcher.fileChanged.connect(self._file_changed)
        viewport.fileLoaded.connect(self._after_load)
        viewport.interacted.connect(self.changed.emit)
        viewport.engineReady.connect(self.changed.emit)

    # --- reading -------------------------------------------------------------------------
    @property
    def engine(self):
        return self.vp.engine

    def value(self, s: catalogue.Setting):
        """Current value for display: engine value for libf3d options, else ours."""
        if s.libf3d:
            if not self.engine:
                return s.default
            o = self.engine.options
            return o[s.key] if o.has_value(s.key) else None
        return self.cli.get(s.key, self._cli_default(s))

    def _cli_default(self, s):
        d = s.default
        if d in (None, ""):
            return None
        t = s.type.lower()
        try:
            if t == "bool":
                return d.lower() == "true"
            if t in ("int",):
                return int(d)
            if t in ("double", "ratio"):
                return float(d)
        except (ValueError, AttributeError):
            return d
        return d

    def app_default(self, s: catalogue.Setting):
        """What 3dOpenView starts with (and Reset returns to); None = unset."""
        if s.key == "ui.filename_info":
            return getattr(self.vp, "managed_filename_info", "")
        if s.key == "scene.up_direction":
            f = self.vp.current_file
            return parse_direction(eng.default_up(f) if f else "+Z")
        if s.key in eng.APP_DEFAULTS:
            return eng.APP_DEFAULTS[s.key]
        return None if s.optional else s.default

    def differs_from_f3d(self, s: catalogue.Setting) -> bool:
        """Should this setting appear in the f3d command?"""
        if s.libf3d:
            if not self.engine:
                return False
            o = self.engine.options
            if not o.has_value(s.key):
                return False
            if s.key == "ui.filename_info" and o[s.key] == self.app_default(s):
                return False  # set by 3dOpenView on load, as the f3d program does itself
            if s.optional or s.default is None:
                return True
            return not _same(o[s.key], s.default)
        return s.key in self.cli

    def is_changed(self, s: catalogue.Setting) -> bool:
        """Differs from what 3dOpenView started with (drives the • marker and Reset)."""
        if s.libf3d:
            if not self.engine:
                return False
            o = self.engine.options
            cur = o[s.key] if o.has_value(s.key) else None
            want = self.app_default(s)
            if cur is None or want is None:
                return (cur is None) != (want is None)
            return not _same(cur, want)
        return s.key in self.cli

    # --- writing -------------------------------------------------------------------------
    def apply(self, key: str, value) -> bool:
        s = self.by_key[key]
        try:
            ok = self._apply_one(s, value)
        except (eng.InvalidValue, ValueError) as exc:
            self.error.emit(s.label, str(exc))
            ok = False
        self.changed.emit()
        return ok

    def _apply_one(self, s, value) -> bool:
        """Apply without reporting: raises InvalidValue/ValueError on a bad value."""
        mode = setting_mode(s)
        if mode == "special":
            raise ValueError("-D/-R name libf3d options directly; every one of them has its "
                             "own control here, and pasted commands may use -D/-R freely.")
        if mode == "action":
            self._action(s)
            return True
        if value is UNSET:
            self.reset(s.key)
            return True
        if mode == "engine":
            return self._apply_engine(s, value)
        return self._apply_cli(s, value, live=(mode == "live"))

    # --- batches (pasted commands, config files, presets) ---------------------------------
    def _reload(self, keep_camera: bool = True):
        if self._batch is not None:
            self._batch["reload"] = True
            self._batch["keep_camera"] &= keep_camera
        else:
            self.vp.reload(keep_camera=keep_camera)

    def _set_up(self, up: str):
        if self._batch is not None:
            self.vp.up = up
            self._batch["reload"] = True
            self._batch["keep_camera"] = False
        else:
            self.vp.set_up(up)

    def reset_all(self, to: str = "f3d"):
        """Every setting back to F3D's defaults (to='f3d', what a command is written
        against) or to 3dOpenView's starting values (to='app')."""
        if self.engine:
            o = self.engine.options
            for s in self.by_key.values():
                if not s.libf3d or s.key == "ui.filename_info":
                    continue
                want = self.app_default(s) if to == "app" else (
                    None if s.optional else s.default)
                if want is None:
                    if o.has_value(s.key):
                        o.remove_value(s.key)
                elif s.key == "scene.up_direction" or (to == "app" and s.key in eng.APP_DEFAULTS):
                    o[s.key] = want
                else:
                    o.reset(s.key)
            self.vp.up = format_value("direction", o["scene.up_direction"])
        self.cli.clear()

    def apply_values(self, items, base: str = "f3d", resets=()) -> list[str]:
        """Apply (key, value) pairs as one change on top of `base` defaults ('f3d', 'app'
        or None to keep the current state). Returns the problems, one line each; the file
        is reloaded at most once."""
        problems = []
        self._batch = {"reload": True, "keep_camera": False} if base else \
            {"reload": False, "keep_camera": True}
        try:
            if base:
                self.reset_all(base)
            if not self.engine and any(self.by_key.get(k) and self.by_key[k].libf3d
                                       for k, _ in items):
                problems.append("The 3D view has not started yet, so F3D options were not "
                                "applied; try again once it shows.")
            for key, value in items:
                s = self.by_key.get(key)
                if s is None:
                    problems.append(f"{key}: not a setting F3D {catalogue.f3d_facts()['f3d_version']} has")
                    continue
                if setting_mode(s) in ("action", "special"):
                    continue
                try:
                    self._apply_one(s, value)
                except (eng.InvalidValue, ValueError) as exc:
                    problems.append(f"{s.cli_flag or s.key}: {exc}")
            for name in resets:
                s = self.by_key[name]
                o = self.engine.options
                if s.optional or s.default is None:
                    if o.has_value(name):
                        o.remove_value(name)
                else:
                    o.reset(name)
            batch = self._batch
        finally:
            self._batch = None
        if self.engine:
            self.vp.up = format_value("direction", self.engine.options["scene.up_direction"])
        reloading = batch["reload"] and bool(self.vp.current_files)
        if reloading:  # camera and animation time are re-applied after the load
            self.vp.reload(keep_camera=batch["keep_camera"])
        elif self.camera_settings_active():
            self.apply_camera()
        for key in ("--frame-rate", "--watch", "--verbose", "--load-plugins"):
            self._live(key)  # also undoes ones the new state no longer has
        if not reloading:
            self._apply_animation_time()
        self.vp.update()
        self.changed.emit()
        return problems

    def apply_blocks(self, blocks, base: str | None = "f3d", keep=()) -> list[str]:
        """Apply settings-file blocks that match the current file (SPEC F-5, F-8), on top
        of F3D's defaults as `f3d --config` would. The Up direction is kept unless the
        file sets one (it follows the file type, SPEC F-2a); so are the settings in `keep`
        (a preset keeps the camera and other model-specific settings)."""
        from . import config
        items, problems = config.block_items(blocks, self.vp.current_file)
        given = {k for k, _ in items}
        kept = []
        for key in ("scene.up_direction", *keep):
            s = self.by_key.get(key)
            if s is None or key in given or not self.differs_from_f3d(s):
                continue
            kept.append((key, self.value(s)))  # engine values / stored CLI values as they are
        return problems + self.apply_values(kept + items, base=base)

    def apply_command(self, text: str, cwd: str | None = None):
        """Load the state an `f3d …` command describes (SPEC F-4). Returns (problems,
        files); files are made absolute against cwd. Nothing is dropped silently."""
        from . import cmdline
        parsed = cmdline.parse(text)
        problems = list(parsed.problems)
        problems += [f"{a}: an action, not a setting (use the Help menu)" for a in parsed.actions]
        items = [(k, Text(v)) for k, v in parsed.values]
        problems += self.apply_values(items, base="f3d", resets=parsed.resets)
        files = [resolve_input(f, cwd) for f in parsed.files]
        return problems, files

    def _apply_engine(self, s, value) -> bool:
        if not self.engine:
            return False
        if s.key == "scene.force_reader":
            name = value.text if isinstance(value, Text) else str(value)
            names = eng.reader_names()
            if name not in names:
                raise eng.InvalidValue(f"F3D has no reader called {name!r}. Choose one of the "
                                       f"listed readers ({len(names)} in this build).")
        if isinstance(value, Text):
            o = self.engine.options
            before = o[s.key] if o.has_value(s.key) else None
            ok = self.engine.interactor.trigger_command(
                f"set {s.key} {quote_for_command(value.text)}")
            if not ok:
                raise ValueError(f"F3D could not read {value.text!r} as a {s.type}.")
            try:  # F3D parsed it; now check the result as for any other value
                eng.validate(s.key, o[s.key])
            except eng.InvalidValue:
                if before is None:
                    o.remove_value(s.key)
                else:
                    o[s.key] = before
                raise
        else:
            eng.set_option(self.engine, s.key, value)
        if s.key == "scene.up_direction":
            self._set_up(format_value("direction", self.engine.options[s.key]))
        if eng.needs_reload(s):
            # a file camera chosen by scene.camera.* must not be overridden by the view
            self._reload(keep_camera=not s.key.startswith("scene.camera."))
            self.message.emit(f"{s.label}: file reloaded to apply")
        self.vp.update()
        return True

    def _apply_cli(self, s, value, live: bool) -> bool:
        if isinstance(value, Text):
            value = self._coerce_text(s, value.text)
        self.cli[s.key] = value
        if live:
            self._live(s.key)
        return True

    def _coerce_text(self, s, text: str):
        t = s.type.lower()
        if t == "bool":
            low = text.strip().lower()
            if low in ("true", "1", "yes", "on"):
                return True
            if low in ("false", "0", "no", "off"):
                return False
            raise ValueError(f"{text!r} is not true or false")
        if s.enum and text not in s.enum:
            raise ValueError(f"must be one of {', '.join(s.enum)}; got {text!r}")
        if t == "int":
            return int(text)
        if t in ("double", "ratio"):
            return float(text)
        if s.key in ("--camera-position", "--camera-focal-point"):
            parse_numbers(text, 3)  # validate now, keep the user's text
        elif t == "direction":
            parse_direction(text)
        elif t.startswith("vector"):
            parse_numbers(text)
        return text

    def reset(self, key: str):
        s = self.by_key[key]
        if s.libf3d:
            if self.engine:
                o = self.engine.options
                want = self.app_default(s)
                if key == "scene.up_direction":
                    o[key] = want
                    self._set_up(format_value("direction", want))
                elif key == "ui.filename_info":
                    o[key] = want
                elif key in eng.APP_DEFAULTS:
                    o[key] = want
                elif key in eng.UNSET_VIA and o.has_value(key):
                    o[key] = eng.UNSET_VIA[key]
                    self.vp.after_render(lambda: (o.remove_value(key),
                                                  QTimer.singleShot(0, self.changed.emit)))
                elif s.optional or s.default is None:
                    was_set = o.has_value(key)
                    o.remove_value(key)
                    if was_set and key.startswith(("model.", "render.", "scene.")) \
                            and not eng.needs_reload(s):
                        # libf3d leaves the last value on the actor when an option is
                        # unset; reloading brings back the model's own value
                        self._reload()
                else:
                    o.reset(key)
                if eng.needs_reload(s):
                    self._reload(keep_camera=not key.startswith("scene.camera."))
                self.vp.update()
        else:
            self.cli.pop(key, None)
            if key in LIVE_KEYS:
                self._live(key)
        self.changed.emit()

    def sync_up(self):
        """The toolbar Up selector / file loading changed the engine's up direction."""
        self.changed.emit()

    # --- live CLI handlers -----------------------------------------------------------------
    def _live(self, key: str):
        if key in CAMERA_KEYS:
            self.apply_camera()
        elif key == "--animation-time":
            self._apply_animation_time()
        elif key == "--frame-rate":
            self.vp.set_frame_rate(float(self.cli.get(key, 30.0)))
        elif key == "--watch":
            self._update_watch()
        elif key in ("--load-plugins", "--plugins-path"):
            self._load_plugins()
        elif key == "--verbose":
            self.logLevelChanged.emit(str(self.cli.get(key, "info")))

    def camera_settings_active(self) -> bool:
        return any(k in self.cli for k in CAMERA_KEYS)

    def apply_camera(self):
        """F3D's CLI camera semantics: auto-fit (zoom factor), then direction, position,
        focal point, view up, view angle; azimuth and elevation last. Becomes the camera
        that 'Reset view' returns to."""
        c = dict(self.cli)

        def op():
            cam = self.engine.window.camera
            cam.reset_to_bounds()
            if "--camera-direction" in c and "--camera-position" not in c:
                d = parse_direction(str(c["--camera-direction"]))
                norm = math.sqrt(sum(v * v for v in d)) or 1.0
                fp, pos = cam.focal_point, cam.position
                dist = math.dist(fp, pos)
                cam.position = tuple(f - v / norm * dist for f, v in zip(fp, d))
                cam.reset_to_bounds()  # fit again, now seen from the new direction
            if "--camera-zoom-factor" in c:
                cam.zoom(float(c["--camera-zoom-factor"]))
            if "--camera-position" in c:
                cam.position = tuple(parse_numbers(str(c["--camera-position"]), 3))
            if "--camera-focal-point" in c:
                cam.focal_point = tuple(parse_numbers(str(c["--camera-focal-point"]), 3))
            if "--camera-view-up" in c:
                cam.view_up = tuple(parse_direction(str(c["--camera-view-up"])))
            if "--camera-view-angle" in c:
                cam.view_angle = float(c["--camera-view-angle"])
            if c.get("--camera-azimuth-angle"):
                cam.azimuth(float(c["--camera-azimuth-angle"]))
            if c.get("--camera-elevation-angle"):
                cam.elevation(float(c["--camera-elevation-angle"]))
            cam.set_current_as_default()
        self.vp.run(op)

    def reset_view(self):
        if self.camera_settings_active():
            self.apply_camera()
        else:
            self.vp.reset_camera()

    def _apply_animation_time(self):
        t = self.cli.get("--animation-time")
        if t is None:
            return

        def op():
            anim = self.engine.scene.animation
            if anim.count():
                anim.load_time(float(t))
        self.vp.run(op)

    def _update_watch(self):
        if self.watcher.files():
            self.watcher.removePaths(self.watcher.files())
        if self.cli.get("--watch") and self.vp.current_files:
            self.watcher.addPaths(self.vp.current_files)

    def _file_changed(self, path: str):
        if self.cli.get("--watch"):
            self.message.emit(f"{Path(path).name} changed on disk — reloading")
            self.vp.reload()

    def _load_plugins(self):
        names = [n.strip() for n in str(self.cli.get("--load-plugins", "")).split(",") if n.strip()]
        paths = [p for p in [self.cli.get("--plugins-path")] if p]
        for n in names:
            try:
                f3d.Engine.load_plugin(n, paths)
                self.message.emit(f"Plugin {n} loaded")
            except Exception as exc:
                self.error.emit("Plugin", f"Could not load plugin {n!r}: {exc}")

    def _after_load(self, _path: str):
        if self.camera_settings_active():
            self.apply_camera()
        if "--animation-time" in self.cli:
            self._apply_animation_time()
        self._update_watch()
        self.changed.emit()

    # --- actions -------------------------------------------------------------------------
    def _action(self, s):
        import html
        e = html.escape
        k = s.key
        if k == "--input":
            self.openRequested.emit()
            return
        if k == "--version":
            info = f3d.Engine.get_lib_info()
            body = (f"<p>F3D {e(info.version_full)}<br>VTK {e(info.vtk_version)}<br>"
                    f"Built {e(info.build_date)} with {e(info.compiler)} on {e(info.build_system)}</p>"
                    "<p><b>Modules</b><br>" + "<br>".join(
                        f"{e(m)}: {'on' if v else 'off'}" for m, v in info.modules.items()) + "</p>"
                    f"<p><small>{e(info.license)}</small></p>")
        elif k == "--list-readers":
            rows = "".join(
                f"<tr><td><b>{e(r.name)}</b></td><td>{e(', '.join(r.extensions))}</td>"
                f"<td>{e(r.description)}</td><td>{e(r.plugin_name)}</td></tr>"
                for r in sorted(f3d.Engine.get_readers_info(), key=lambda r: r.name.lower()))
            body = ("<table cellspacing=4><tr><th align=left>Reader</th><th align=left>Extensions"
                    "</th><th align=left>Description</th><th align=left>Plugin</th></tr>"
                    f"{rows}</table>")
        elif k == "--list-bindings":
            if not self.engine:
                return
            if not self.vp.current_files:
                # libf3d 4.0.1 segfaults documenting some bindings (e.g. Y) with an empty
                # scene, so only ask once a model is loaded.
                self.infoRequested.emit(s.label, "<p>Open a model first: F3D describes each "
                                        "shortcut against the loaded model.</p>")
                return
            it = self.engine.interactor
            parts = []
            for g in it.get_bind_groups():
                rows = []
                for b in it.get_binds_for_group(g):
                    doc, val = it.get_binding_documentation(b)
                    rows.append(f"<tr><td><code>{e(b.format())}</code></td><td>{e(doc)}</td>"
                                f"<td>{e(val)}</td></tr>")
                parts.append(f"<h4>{e(g)}</h4><table cellspacing=4>{''.join(rows)}</table>")
            body = "".join(parts)
        elif k == "--list-rendering-backends":
            body = "<ul>" + "".join(
                f"<li>{e(n)}: {'available' if ok else 'not available'}</li>"
                for n, ok in f3d.Engine.get_rendering_backend_list().items()) + "</ul>"
        elif k == "--scan-plugins":
            paths = [p for p in [self.cli.get("--plugins-path")] if p]
            found = []
            for p in paths or [""]:
                try:
                    found += f3d.Engine.get_plugins_list(p)
                except Exception:
                    pass
            body = ("<ul>" + "".join(f"<li>{e(x)}</li>" for x in found) + "</ul>") if found \
                else "<p>No plugins found in the standard folders or the plugin folder.</p>"
        elif k == "--list-video-encoders":
            body = "<p>Video encoders are listed by the f3d program: <code>f3d --list-video-encoders</code>.</p>"
        else:  # --help
            facts = catalogue.f3d_facts()
            rows = "".join(
                f"<tr><td><code>{e(c['flag'])}</code></td><td>{e(c.get('short') or '')}</td>"
                f"<td>{e(c['section'])}</td></tr>" for c in facts["cli_options"])
            body = (f"<p>F3D {e(facts['f3d_version'])} command-line options "
                    f"({len(facts['cli_options'])}). Each one has a control in these panels; "
                    "use the ? buttons for details.</p>"
                    f"<table cellspacing=4>{rows}</table>")
        self.infoRequested.emit(s.label, body)

    # --- command -------------------------------------------------------------------------
    def command_args(self) -> list[str]:
        """The f3d command reproducing the current state (SPEC F-4, 5.2)."""
        args = ["f3d"]
        for s in catalogue.settings():
            if setting_mode(s) in ("action", "special") or not self.differs_from_f3d(s):
                continue
            v = self.value(s)
            flag = s.cli_flag
            if s.libf3d and not flag:
                args.append(f"-D{s.key}={format_value(s.type, v)}")
            elif s.type.lower() == "bool":
                args.append(flag if v else f"{flag}=false")
            else:
                args.append(f"{flag}={format_value(s.type, v)}")
        args += self.vp.current_files or ([str(p) for p in self.vp._pending]
                                           if isinstance(self.vp._pending, list) else [])
        return args

    def command_line(self) -> str:
        return shlex.join(self.command_args())
