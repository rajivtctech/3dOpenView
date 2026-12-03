# SPDX-License-Identifier: GPL-3.0-or-later
"""Model information (SPEC F-9) and the F3D log.

libf3d's SceneInfo gives only counts. The rest — reader used, data arrays with their
ranges, bounding box, cameras — F3D writes to its log at DEBUG level while loading, so
we capture the log and parse it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import f3d
from PySide6.QtCore import QObject, Signal

LEVEL_NAMES = {"debug": f3d.Log.DEBUG, "info": f3d.Log.INFO, "warning": f3d.Log.WARN,
               "error": f3d.Log.ERROR, "quiet": f3d.Log.QUIET}
_RANK = {"DEBUG": 0, "INFO": 1, "WARN": 2, "ERROR": 3}


class LogHub(QObject):
    """Receives every libf3d log line (always captured at DEBUG) and re-emits it."""

    line = Signal(str, str)  # level name (DEBUG/INFO/WARN/ERROR), text

    _instance = None

    @classmethod
    def get(cls) -> "LogHub":
        if cls._instance is None:
            cls._instance = cls()
            f3d.Log.set_verbose_level(f3d.Log.DEBUG)
            f3d.Log.forward(cls._instance._forward)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.recording: list[str] | None = None

    def _forward(self, level, msg: str):
        name = str(level).split(".")[-1]
        if self.recording is not None:
            self.recording.extend(msg.splitlines() or [""])
        self.line.emit(name, msg)

    def start_recording(self):
        self.recording = []

    def stop_recording(self) -> list[str]:
        lines, self.recording = self.recording or [], None
        return lines


def level_passes(level_name: str, threshold: str) -> bool:
    """Should a line at level_name be shown when the user chose `threshold`?"""
    if threshold == "quiet":
        return False
    want = {"debug": 0, "info": 1, "warning": 2, "error": 3}[threshold]
    return _RANK.get(level_name, 1) >= want


@dataclass
class ArrayInfo:
    name: str
    association: str          # point, cell, field
    dtype: str
    ranges: list[tuple[float, float]]

    @property
    def components(self) -> int:
        return len(self.ranges)


@dataclass
class ModelInfo:
    files: list[str] = field(default_factory=list)
    readers: list[str] = field(default_factory=list)
    points: int = 0
    cells: int = 0
    actors: int = 0
    bounds: str = ""
    arrays: list[ArrayInfo] = field(default_factory=list)
    animations: list[str] = field(default_factory=list)
    time_range: tuple[float, float] = (0.0, 0.0)
    cameras: list[str] = field(default_factory=list)
    parts: list[str] = field(default_factory=list)

    def array_names(self, association: str | None = None) -> list[str]:
        return [a.name for a in self.arrays if association in (None, a.association)]


_READER = re.compile(r'Found a reader for "(.*)" : "(.*)"')
_ARR_HEAD = re.compile(r"^\s*(\d+) (point|cell|field) data array\(s\):")
_ARR = re.compile(r"^\s{2,}(.+?) : (\w+) :((?: \[[^\]]*\])+)\s*$")
_RANGE = re.compile(r"\[([^,\]]+), ([^\]]+)\]")


def parse_load_log(lines: list[str], info: ModelInfo) -> ModelInfo:
    assoc = None
    in_cams = False
    for ln in lines:
        if m := _READER.search(ln):
            info.readers.append(m.group(2))
            continue
        if m := _ARR_HEAD.match(ln):
            assoc = m.group(2)
            in_cams = False
            continue
        if assoc and (m := _ARR.match(ln)):
            ranges = []
            for lo, hi in _RANGE.findall(m.group(3)):
                try:
                    ranges.append((float(lo), float(hi)))
                except ValueError:
                    ranges.append((float("nan"), float("nan")))
            info.arrays.append(ArrayInfo(m.group(1).strip(), assoc, m.group(2), ranges))
            continue
        if ln.startswith("Scene bounding box:"):
            info.bounds = ln.split(":", 1)[1].strip()
            assoc = None
        elif ln.startswith("Camera(s) available are:"):
            in_cams = True
        elif in_cams and ln.strip() and not ln.startswith(("No ", "Number")):
            info.cameras.append(ln.strip())
        elif not ln.strip():
            in_cams = False
    return info


def collect(engine: f3d.Engine, files: list[str], log_lines: list[str]) -> ModelInfo:
    si = engine.scene.get_scene_info()
    info = ModelInfo(files=list(files), points=si.number_of_points, cells=si.number_of_cells,
                     actors=si.number_of_actors)
    parse_load_log(log_lines, info)
    anim = engine.scene.animation
    if anim.count() > 0:
        names = anim.get_names()
        if names != ["default"]:
            info.animations = names
            info.time_range = tuple(anim.get_time_range())
    try:
        info.parts = [n.label for n in engine.scene.get_scene_hierarchy() if n.label]
    except Exception:
        pass
    return info


def info_html(info: ModelInfo | None) -> str:
    import html
    from pathlib import Path
    if info is None:
        return "<p><i>No model loaded.</i></p>"
    e = html.escape
    rows = []
    for f in info.files:
        p = Path(f)
        size = f"{p.stat().st_size / 1024:,.1f} KiB" if p.exists() else ""
        rows.append(("File", f"{e(p.name)} <small>{e(size)}</small>"))
    rows.append(("Read by", e(", ".join(dict.fromkeys(info.readers))) or "—"))
    rows.append(("Points", f"{info.points:,}"))
    rows.append(("Cells", f"{info.cells:,}"))
    rows.append(("Parts", f"{info.actors:,}"))
    if info.bounds:
        rows.append(("Size (bounds)", e(info.bounds)))
    if info.animations:
        t0, t1 = info.time_range
        rows.append(("Animations", e(", ".join(info.animations)) + f" <small>({t0:g}–{t1:g} s)</small>"))
    else:
        rows.append(("Animations", "none"))
    rows.append(("Cameras in file", e(", ".join(info.cameras)) if info.cameras else "none"))
    table = "".join(f"<tr><td><b>{k}</b>&nbsp;&nbsp;</td><td>{v}</td></tr>" for k, v in rows)
    arrays = ""
    if info.arrays:
        items = []
        for a in info.arrays:
            rng = " ".join(f"[{lo:g}, {hi:g}]" for lo, hi in a.ranges)
            items.append(f"<li><b>{e(a.name)}</b> — {a.association}, {e(a.dtype)}, "
                         f"{a.components} component{'s' if a.components != 1 else ''}: {e(rng)}</li>")
        arrays = "<p><b>Data arrays</b> (usable in Data colouring)</p><ul>" + "".join(items) + "</ul>"
    parts = ""
    if len(info.parts) > 1:
        parts = ("<p><b>Parts tree</b></p><ul>"
                 + "".join(f"<li>{e(p)}</li>" for p in info.parts[:200]) + "</ul>")
    return f"<table>{table}</table>{arrays}{parts}"
