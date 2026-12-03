# SPDX-License-Identifier: GPL-3.0-or-later
"""Rendering to image files (SPEC F-6) and batch / turntable rendering (F-7).

Everything here is free of Qt so that it runs in the worker process: the GUI writes a job
(JSON) and starts `3dopenview --batch-worker JOB.json`, which renders with its own offscreen
F3D engine and reports progress as one JSON line per event on stdout. The on-screen view is
never touched, the window stays responsive, and Cancel simply ends the process.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

PREFIX = "@3dov "          # marks our progress lines among anything else on stdout
VIEWS = ("front", "back", "left", "right", "top", "bottom", "isometric")
VIEW_LABELS = {"camera": "Current camera", "front": "Front", "back": "Back", "left": "Left",
               "right": "Right", "top": "Top", "bottom": "Bottom", "isometric": "Isometric"}
# Options that belong to one file, not to the look: set per item by the worker.
PER_FILE = {"scene.up_direction", "ui.filename_info"}


# --- camera views ---------------------------------------------------------------------------
def _unit(v):
    n = math.sqrt(sum(c * c for c in v)) or 1.0
    return [c / n for c in v]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def view_frame(up) -> tuple[list[float], list[float], list[float]]:
    """(up, right, forward) for a model whose up is `up`. Forward is the direction the
    camera looks in F3D's own initial view (+Y up → looking along -Z, +Z up → along +Y),
    so 'front' is the view `f3d --up=… file` opens with."""
    u = _unit(up)
    x = [1.0, 0.0, 0.0] if abs(u[0]) < 0.9 else [0.0, 1.0, 0.0]
    r = _unit([a - _dot(x, u) * b for a, b in zip(x, u)])   # x made perpendicular to up
    return u, r, _cross(u, r)


def view_vectors(name: str, up) -> tuple[list[float], list[float]]:
    """(direction the camera looks, camera view-up) for a named view."""
    u, r, f = view_frame(up)
    neg = lambda v: [-c for c in v]  # noqa: E731
    table = {
        "front": (f, u), "back": (neg(f), u),
        "left": (r, u), "right": (neg(r), u),          # left view: camera on the left side
        "top": (neg(u), f), "bottom": (u, neg(f)),
        "isometric": (_unit([a - b - c for a, b, c in zip(f, r, u)]), u),  # front-right-top
    }
    if name not in table:
        raise ValueError(f"unknown view {name!r}; one of {', '.join(VIEWS)}")
    return table[name]


def apply_view(camera, name: str, up, zoom: float = 0.9) -> None:
    """Turn an F3D camera to a named view and fit the model in it."""
    d, vup = view_vectors(name, up)
    camera.reset_to_bounds(zoom)
    fp, pos = camera.focal_point, camera.position
    dist = math.dist(fp, pos) or 1.0
    camera.position = tuple(c - k * dist for c, k in zip(fp, d))
    camera.view_up = tuple(vup)
    camera.reset_to_bounds(zoom)


def orbit(camera, up, degrees: float) -> None:
    """Turntable step: swing the camera around the model's up axis through the focal point
    (camera.azimuth() turns about the camera's own view-up, which is tilted in an isometric
    view and makes the model tumble)."""
    k = _unit(up)
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    fp = camera.focal_point
    v = [p - f for p, f in zip(camera.position, fp)]
    kv, kxv = _dot(k, v), _cross(k, v)
    rot = [vi * c + kx * s + ki * kv * (1 - c) for vi, kx, ki in zip(v, kxv, k)]  # Rodrigues
    camera.position = tuple(f + r for f, r in zip(fp, rot))
    camera.view_up = tuple(k)


# --- jobs -----------------------------------------------------------------------------------
def engine_options(engine) -> dict:
    """The options set in an engine (the current look), without the per-file ones."""
    o = engine.options
    out = {}
    for name in o.get_all_names():
        if name in PER_FILE or not o.has_value(name):
            continue
        v = o[name]
        out[name] = list(v) if isinstance(v, tuple) else v
    return out


def output_names(files, pattern: str = "{stem}") -> list[str]:
    """One file name stem per model; names that would collide get _2, _3 …"""
    seen: dict[str, int] = {}
    out = []
    for f in files:
        base = pattern.format(stem=Path(f).stem)
        n = seen.get(base.lower(), 0) + 1
        seen[base.lower()] = n
        out.append(base if n == 1 else f"{base}_{n}")
    return out


def make_job(items, *, size, options, out_dir=None, view="front", camera=None, up=None,
             transparent=False, turntable=0, overwrite=True, filename_info=False,
             zoom=0.9) -> dict:
    """items: [{"files": [...], "out": "name or full path"}]. A relative "out" goes into
    out_dir. view: one of VIEWS, or "camera" with camera = {position, focal_point, view_up,
    view_angle}. up: forced up direction (text), else each file's own (SPEC F-2a)."""
    return {"version": 1, "items": items, "size": list(size), "options": options,
            "out_dir": str(out_dir) if out_dir else None, "view": view, "camera": camera,
            "up": up, "transparent": transparent, "turntable": int(turntable),
            "overwrite": overwrite, "filename_info": filename_info, "zoom": zoom}


def outputs_for(job: dict, item: dict) -> list[Path]:
    out = Path(item["out"])
    if not out.is_absolute():
        out = Path(job["out_dir"] or ".") / out
    if out.suffix.lower() != ".png":
        out = out.with_name(out.name + ".png")
    n = job.get("turntable") or 0
    if n <= 1:
        return [out]
    width = max(3, len(str(n - 1)))
    return [out.with_name(f"{out.stem}_{k:0{width}d}.png") for k in range(n)]


def camera_state(camera) -> dict:
    return {"position": list(camera.position), "focal_point": list(camera.focal_point),
            "view_up": list(camera.view_up), "view_angle": float(camera.view_angle)}


# --- worker ---------------------------------------------------------------------------------
def emit(event: str, **data) -> None:
    line = PREFIX + json.dumps({"event": event, **data}) + "\n"
    if sys.stdout is not None:
        sys.stdout.write(line)
        sys.stdout.flush()
    else:  # a windowed Windows build has no sys.stdout, but the pipe handle is there
        os.write(1, line.encode("utf-8"))


def _save(image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    image.save(str(part))                 # PNG is f3d's default format
    os.replace(part, path)                # never a half-written image under the real name


def run_job(job: dict, report=emit) -> int:
    import f3d

    from .engine import default_up
    from .values import parse_direction

    f3d.Log.set_verbose_level(f3d.Log.VerboseLevel.ERROR)
    engine = f3d.Engine.create(True)
    engine.window.size = tuple(int(v) for v in job["size"])
    bad = []
    for name, value in job["options"].items():
        try:
            engine.options[name] = value
        except Exception as exc:  # noqa: BLE001 — report and go on
            bad.append(f"{name}: {exc}")
    items = job["items"]
    report("start", n=len(items), problems=bad)
    failed = 0
    for i, item in enumerate(items):
        files = [str(f) for f in item["files"]]
        outs = outputs_for(job, item)
        if not job.get("overwrite", True) and all(p.exists() for p in outs):
            report("item", i=i, files=files, outputs=[str(p) for p in outs], skipped=True)
            continue
        try:
            up_text = job.get("up") or default_up(files[0])
            up = parse_direction(up_text)
            engine.options["scene.up_direction"] = up
            if job.get("filename_info"):
                engine.options["ui.filename_info"] = ", ".join(Path(f).name for f in files)
            engine.scene.clear()
            for f in files:
                engine.scene.add(f)
            cam = engine.window.camera
            engine.window.render()
            if job.get("view") == "camera" and job.get("camera"):
                c = job["camera"]
                cam.position, cam.focal_point = tuple(c["position"]), tuple(c["focal_point"])
                cam.view_up, cam.view_angle = tuple(c["view_up"]), c["view_angle"]
            else:
                apply_view(cam, job.get("view") or "front", up, job.get("zoom", 0.9))
            step = 360.0 / len(outs)
            for k, path in enumerate(outs):
                if k:
                    orbit(cam, up, step)
                _save(engine.window.render_to_image(bool(job.get("transparent"))), path)
            report("item", i=i, files=files, outputs=[str(p) for p in outs])
        except Exception as exc:  # noqa: BLE001 — one bad model must not stop the batch
            failed += 1
            report("item", i=i, files=files, outputs=[], error=f"{type(exc).__name__}: {exc}")
    report("done", failed=failed)
    return 1 if failed else 0


def worker_main(job_path: str) -> int:
    with open(job_path, encoding="utf-8") as fh:
        return run_job(json.load(fh))


def worker_command(job_path: str) -> tuple[str, list[str]]:
    """Program and arguments that start the worker, from source or from a frozen build."""
    if getattr(sys, "frozen", False):
        return sys.executable, ["--batch-worker", job_path]
    root = str(Path(__file__).resolve().parent.parent)   # importable from any folder
    code = (f"import sys; sys.path.insert(0, {root!r}); "
            "from threedopenview.render import worker_main; sys.exit(worker_main(sys.argv[1]))")
    return sys.executable, ["-c", code, job_path]
