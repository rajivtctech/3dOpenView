# SPDX-License-Identifier: GPL-3.0-or-later
"""F3D configuration files and presets (SPEC F-5, F-8).

The format is F3D's own (third_party/f3d-docs-v4.0.1/06-CONFIGURATION_FILE.md): a JSON
array of blocks, each with optional "match" (+ "match-type": regex, glob or exact),
"options" (CLI long names without "--", or libf3d names; a leading "!" makes an option
imperative) and "bindings". Presets are such files with one block, so they also work with
`f3d --config=<file>`.

Files are written atomically, keeping the previous version as <name>.bak (SPEC 5.4).
Unknown keys in a block are kept as they are when the file is saved again.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import catalogue
from .controls import Text
from .values import format_value

MATCH_TYPES = ("regex", "glob", "exact")

# F3D: these cannot be set in a config file.
NOT_IN_CONFIG = {"--help", "--version", "--list-readers", "--list-rendering-backends",
                 "--list-video-encoders", "--scan-plugins", "--config", "--no-config",
                 "--define", "--reset", "--input"}

# Kept out of presets: they belong to the model or the moment, not to a "look".
NOT_IN_PRESETS = {"scene.up_direction", "ui.filename_info", "scene.force_reader",
                  "scene.camera.index", "--animation-time", "--output", "--resolution",
                  "--position", "--watch"} | {
    k for k in ("--camera-position", "--camera-focal-point", "--camera-view-up",
                "--camera-view-angle", "--camera-direction", "--camera-zoom-factor",
                "--camera-azimuth-angle", "--camera-elevation-angle")}


class ConfigError(ValueError):
    pass


@dataclass
class Block:
    options: dict = field(default_factory=dict)
    bindings: dict = field(default_factory=dict)
    match: str | None = None
    match_type: str = "regex"
    extra: dict = field(default_factory=dict)   # keys we do not use, kept on save

    def to_json(self) -> dict:
        d = dict(self.extra)
        if self.match:
            if self.match_type != "regex":
                d["match-type"] = self.match_type
            d["match"] = self.match
        if self.options:
            d["options"] = self.options
        if self.bindings:
            d["bindings"] = self.bindings
        return d

    @classmethod
    def from_json(cls, d) -> "Block":
        if not isinstance(d, dict):
            raise ConfigError("each block must be a JSON object")
        d = dict(d)
        b = cls(options=d.pop("options", {}) or {}, bindings=d.pop("bindings", {}) or {},
                match=d.pop("match", None), match_type=d.pop("match-type", "regex"))
        b.extra = d
        if not isinstance(b.options, dict) or not isinstance(b.bindings, dict):
            raise ConfigError('"options" and "bindings" must be JSON objects')
        if b.match_type not in MATCH_TYPES:
            raise ConfigError(f'"match-type" must be one of {", ".join(MATCH_TYPES)}')
        return b


# --- files ----------------------------------------------------------------------------------

def loads(text: str) -> list[Block]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"not valid JSON: {exc}") from exc
    if isinstance(data, dict):  # be forgiving: a single block
        data = [data]
    if not isinstance(data, list):
        raise ConfigError("an F3D settings file is a JSON list of blocks")
    return [Block.from_json(d) for d in data]


def read(path) -> list[Block]:
    p = Path(path)
    if p.is_dir():  # a config directory: its .json files in alphabetical order
        blocks = []
        for f in sorted(p.glob("*.json")):
            blocks += read(f)
        return blocks
    try:
        return loads(p.read_text(encoding="utf-8"))
    except ConfigError as exc:
        raise ConfigError(f"{p.name}: {exc}") from exc


def dumps(blocks: list[Block]) -> str:
    return json.dumps([b.to_json() for b in blocks], indent=2, ensure_ascii=False) + "\n"


def write(path, blocks: list[Block]) -> Path | None:
    """Write atomically; an existing file is kept as <file>.bak. Returns the backup path."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    text = dumps(blocks)
    fd, tmp = tempfile.mkstemp(prefix=f".{p.name}.", suffix=".tmp", dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        backup = None
        if p.exists():
            backup = p.with_name(p.name + ".bak")
            shutil.copy2(p, backup)
        os.replace(tmp, p)
        return backup
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


# --- matching -------------------------------------------------------------------------------

def _glob_to_regex(pattern: str) -> str:
    out, i = [], 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
            continue
        if pattern.startswith("**", i):
            out.append(".*")
            i += 2
            continue
        if c == "*":
            out.append("[^/]*")
        elif c == "?":
            out.append("[^/]")
        elif c == "{":
            j = pattern.find("}", i)
            if j > 0:
                out.append("(?:" + "|".join(re.escape(x) for x in pattern[i + 1:j].split(","))
                           + ")")
                i = j + 1
                continue
            out.append(re.escape(c))
        elif c == "[":
            j = pattern.find("]", i)
            if j > 0:
                out.append(pattern[i:j + 1])
                i = j + 1
                continue
            out.append(re.escape(c))
        else:
            out.append(re.escape(c))
        i += 1
    return "".join(out)


def matches(block: Block, filename: str | None) -> bool:
    """Does the block apply to this file? A block without "match" applies to every file.
    regex: the whole path must match (F3D's example ".*vt." matches any .vtk/.vtp …).
    glob: `**` crosses folders, `*` does not; a pattern without '/' is tried on the file
    name. exact: the full path."""
    if not block.match:
        return True
    if not filename:
        return False
    path = Path(filename).as_posix()
    try:
        if block.match_type == "exact":
            return Path(block.match).resolve().as_posix() == Path(filename).resolve().as_posix()
        if block.match_type == "glob":
            rx = _glob_to_regex(block.match)
            target = Path(filename).name if "/" not in block.match else path
            return re.fullmatch(rx, target) is not None or (
                "/" in block.match and fnmatch.fnmatch(path, block.match))
        return re.fullmatch(block.match, path) is not None
    except re.error:
        return False


# --- names and values -------------------------------------------------------------------

def resolve(name: str) -> tuple[str | None, bool]:
    """Config option name → (setting key or None, imperative)."""
    imperative = name.startswith("!")
    n = name[1:] if imperative else name
    if n in catalogue.f3d_facts()["libf3d_options"]:
        return n, imperative
    from .cmdline import tables
    longs, _ = tables()
    info = longs.get("--" + n)
    return (info.key if info else None), imperative


def to_setting_value(s: catalogue.Setting, v):
    """JSON value from a config file → value for Controller (F3D parses strings)."""
    t = s.type.lower()
    if isinstance(v, bool):
        return v if t == "bool" else Text("true" if v else "false")
    if isinstance(v, (int, float)) and t in ("int", "double", "ratio"):
        return v
    if isinstance(v, list):
        return Text(",".join(str(x) for x in v))
    return Text(str(v))


def to_json_value(s: catalogue.Setting, v):
    t = s.type.lower()
    if t == "bool":
        return bool(v)
    if t in ("int", "double", "ratio") and isinstance(v, (int, float)) and not isinstance(v, bool):
        return v
    return format_value(s.type, v)


def config_name(s: catalogue.Setting) -> str:
    """The name to write: the CLI long name when there is one (as F3D's own examples)."""
    return s.cli_flag[2:] if s.cli_flag and s.cli_flag.startswith("--") else s.key


def _implicit(s: catalogue.Setting) -> str | None:
    from .cmdline import tables
    info = tables()[0].get(s.cli_flag or "")
    return info.implicit if info else None


def block_items(blocks: list[Block], filename: str | None):
    """(setting key, value) pairs that apply to `filename`, in order, and problems."""
    by_key = {s.key: s for s in catalogue.settings()}
    items, problems, imperative = [], [], []
    for n, b in enumerate(blocks, 1):
        if not matches(b, filename):
            continue
        for name, v in b.options.items():
            key, imp = resolve(name)
            if key is None:
                problems.append(f"block {n}: unknown option {name!r}")
                continue
            s = by_key[key]
            if (s.cli_flag or "") in NOT_IN_CONFIG or key in NOT_IN_CONFIG:
                problems.append(f"block {n}: {name!r} cannot be set in a settings file (F3D)")
                continue
            implicit = _implicit(s)
            if v is True and s.type != "bool" and implicit:
                # like the bare flag on the command line (`--anti-aliasing` = fxaa); F3D's
                # own docs still show `"anti-aliasing": true` from when it was a bool
                v = implicit
            items.append((key, to_setting_value(s, v)))
            if imp:
                imperative.append(name)
    if imperative:
        problems.append("imperative options (!) are applied like ordinary ones here: "
                        + ", ".join(imperative))
    return items, problems


def state_block(ctl, for_preset: bool = False) -> Block:
    """The current settings that differ from F3D's defaults, as one block."""
    opts = {}
    for s in catalogue.settings():
        flag = s.cli_flag or ""
        if flag in NOT_IN_CONFIG or s.key in NOT_IN_CONFIG:
            continue
        if for_preset and s.key in NOT_IN_PRESETS:
            continue
        from .controller import setting_mode
        if setting_mode(s) in ("action", "special") or not ctl.differs_from_f3d(s):
            continue
        opts[config_name(s)] = to_json_value(s, ctl.value(s))
    return Block(options=opts)


# --- where F3D looks ------------------------------------------------------------------------

def f3d_install_dir() -> Path | None:
    exe = shutil.which("f3d")
    return Path(exe).resolve().parent.parent if exe else None


def search_dirs() -> list[Path]:
    """Folders F3D searches for config(.json|.d), in its reading order (later wins)."""
    inst = f3d_install_dir()
    home = Path.home()
    if sys.platform.startswith("win"):
        dirs = [inst / "share/f3d/configs" if inst else None,
                Path(os.environ.get("APPDATA", home / "AppData/Roaming")) / "f3d"]
    elif sys.platform == "darwin":
        dirs = [Path("/usr/local/etc/f3d"),
                home / "Library/Application Support/f3d"]
    else:
        xdg = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
        dirs = [Path("/etc/f3d"), Path("/usr/share/f3d/configs"),
                inst / "share/f3d/configs" if inst else None,
                inst / "etc/f3d" if inst else None, xdg / "f3d"]
    seen, out = set(), []
    for d in dirs:
        if d is not None and d not in seen:
            seen.add(d)
            out.append(d)
    return out


def f3d_config_files(stem: str = "config") -> list[tuple[Path, bool]]:
    """Every place F3D would look for `stem`, in order, with whether it exists."""
    out = []
    for d in search_dirs():
        for cand in (d / f"{stem}.json", d / f"{stem}.d"):
            out.append((cand, cand.exists()))
    return out


# --- presets ----------------------------------------------------------------------------

BUILTIN_DIR = Path(__file__).parent / "data" / "presets"


def preset_dir() -> Path:
    from PySide6.QtCore import QStandardPaths
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation)
    return Path(base) / "presets"


def safe_name(name: str) -> str:
    name = name.strip()
    if not name or any(c in name for c in '/\\:*?"<>|') or name.startswith("."):
        raise ConfigError("A preset name cannot be empty, start with '.', or contain "
                          '/ \\ : * ? " < > |')
    return name


def list_presets(user_dir: Path | None = None) -> list[tuple[str, Path, bool]]:
    """(name, path, built_in); a user preset with a built-in's name replaces it."""
    found: dict[str, tuple[Path, bool]] = {}
    for f in sorted(BUILTIN_DIR.glob("*.json")):
        found[f.stem] = (f, True)
    d = user_dir or preset_dir()
    if d.is_dir():
        for f in sorted(d.glob("*.json")):
            found[f.stem] = (f, False)
    return [(n, p, b) for n, (p, b) in sorted(found.items(), key=lambda kv: kv[0].lower())]
