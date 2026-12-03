# SPDX-License-Identifier: GPL-3.0-or-later
"""Render to image (SPEC F-6) and batch / turntable (F-7): the Qt-free core and the worker."""
import json
import subprocess
from pathlib import Path

import pytest
from PySide6.QtGui import QImage

from threedopenview import render

DATA = Path(__file__).parent / "data"
STL = str(DATA / "lblock.stl")


def close(a, b):
    return all(abs(x - y) < 1e-9 for x, y in zip(a, b))


def test_views_follow_f3d_initial_camera():
    d, vup = render.view_vectors("front", [0, 0, 1])
    assert close(d, [0, 1, 0]) and close(vup, [0, 0, 1])      # f3d --up=+Z looks along +Y
    d, vup = render.view_vectors("front", [0, 1, 0])
    assert close(d, [0, 0, -1]) and close(vup, [0, 1, 0])     # f3d default looks along -Z
    d, _ = render.view_vectors("isometric", [0, 0, 1])
    assert close(d, [-(3 ** -0.5), 3 ** -0.5, -(3 ** -0.5)])
    d, vup = render.view_vectors("top", [0, 0, 1])
    assert close(d, [0, 0, -1]) and close(vup, [0, 1, 0])
    d, _ = render.view_vectors("right", [0, 0, 1])
    assert close(d, [-1, 0, 0])                                # camera on +X, looking back
    for name in render.VIEWS:                                  # up along X works too
        d, vup = render.view_vectors(name, [1, 0, 0])
        assert abs(sum(a * b for a, b in zip(d, vup))) < 0.99  # never parallel (VTK
        # straightens a slanted view-up, as for isometric)
    with pytest.raises(ValueError):
        render.view_vectors("sideways", [0, 0, 1])


def test_output_names_never_collide():
    assert render.output_names(["a/part.stl", "b/part.stl", "c/PART.obj", "d/x.stl"]) == \
        ["part", "part_2", "PART_3", "x"]


def test_turntable_output_names(tmp_path):
    job = render.make_job([], size=(10, 10), options={}, out_dir=tmp_path, turntable=12)
    outs = render.outputs_for(job, {"files": [STL], "out": "lblock"})
    assert [p.name for p in outs[:2]] == ["lblock_000.png", "lblock_001.png"] and len(outs) == 12
    job["turntable"] = 0
    assert render.outputs_for(job, {"files": [STL], "out": str(tmp_path / "x.png")}) == \
        [tmp_path / "x.png"]


def run(job):
    events = []
    rc = render.run_job(job, report=lambda e, **d: events.append({"event": e, **d}))
    return rc, events


def test_single_image_size_and_transparency(tmp_path):
    job = render.make_job([{"files": [STL], "out": "solid"}], size=(320, 200),
                          options={"render.background.color": [0.2, 0.3, 0.4]},
                          out_dir=tmp_path, view="isometric")
    rc, ev = run(job)
    assert rc == 0 and ev[-1] == {"event": "done", "failed": 0}
    img = QImage(str(tmp_path / "solid.png"))
    assert (img.width(), img.height()) == (320, 200) and not img.hasAlphaChannel()
    corner = img.pixelColor(2, 2)
    assert (corner.red(), corner.green(), corner.blue()) == (51, 76, 102)  # the set background

    job.update(transparent=True, items=[{"files": [STL], "out": "clear"}])
    assert run(job)[0] == 0
    img = QImage(str(tmp_path / "clear.png"))
    assert img.hasAlphaChannel() and img.pixelColor(2, 2).alpha() == 0
    assert img.pixelColor(100, 100).alpha() == 255                       # the model itself
    assert not list(tmp_path.glob("*.part"))


def test_turntable_frames_differ(tmp_path):
    job = render.make_job([{"files": [STL], "out": "spin"}], size=(160, 120), options={},
                          out_dir=tmp_path, view="front", turntable=4)
    assert run(job)[0] == 0
    frames = sorted(tmp_path.glob("spin_*.png"))
    assert len(frames) == 4
    assert len({f.read_bytes() for f in frames}) == 4


def test_camera_view_reproduces_given_camera(tmp_path):
    cam = {"position": [20, -97.6, 15], "focal_point": [20, 15, 15], "view_up": [0, 0, 1],
           "view_angle": 30.0}
    job = render.make_job([{"files": [STL], "out": "a"}], size=(160, 120), options={},
                          out_dir=tmp_path, view="camera", camera=cam)
    assert run(job)[0] == 0
    job.update(view="front", items=[{"files": [STL], "out": "b"}])
    assert run(job)[0] == 0
    assert (tmp_path / "a.png").read_bytes() != (tmp_path / "b.png").read_bytes()


def test_bad_file_reported_and_batch_goes_on(tmp_path):
    bad = tmp_path / "broken.stl"
    bad.write_text("not a model")
    items = [{"files": [str(bad)], "out": "broken"}, {"files": [STL], "out": "good"}]
    rc, ev = run(render.make_job(items, size=(64, 48), options={}, out_dir=tmp_path))
    item = [e for e in ev if e["event"] == "item"]
    assert rc == 1 and ev[-1]["failed"] == 1
    assert item[0]["error"] and not item[0]["outputs"]
    assert item[1]["outputs"] and (tmp_path / "good.png").exists()


def test_existing_images_skipped_unless_overwrite(tmp_path):
    (tmp_path / "lblock.png").write_bytes(b"old")
    job = render.make_job([{"files": [STL], "out": "lblock"}], size=(64, 48), options={},
                          out_dir=tmp_path, overwrite=False)
    _, ev = run(job)
    assert ev[1]["skipped"] and (tmp_path / "lblock.png").read_bytes() == b"old"
    job["overwrite"] = True
    run(job)
    assert (tmp_path / "lblock.png").read_bytes() != b"old"


def test_per_file_up_follows_file_type(tmp_path):
    items = [{"files": [STL], "out": "own"}]                            # STL: +Z by type
    job = render.make_job(items, size=(96, 72), options={}, out_dir=tmp_path)
    run(job)
    job.update(up="+Y", items=[{"files": [STL], "out": "forced"}])
    run(job)
    assert (tmp_path / "own.png").read_bytes() != (tmp_path / "forced.png").read_bytes()


def test_worker_process_reports_json_lines(tmp_path):
    job = render.make_job([{"files": [STL], "out": "w"}], size=(64, 48),
                          options={"render.show_edges": True}, out_dir=tmp_path)
    jf = tmp_path / "job.json"
    jf.write_text(json.dumps(job))
    prog, args = render.worker_command(str(jf))
    r = subprocess.run([prog, *args], capture_output=True, text=True, timeout=120,
                       cwd=Path(__file__).parent.parent)
    lines = [json.loads(ln[len(render.PREFIX):]) for ln in r.stdout.splitlines()
             if ln.startswith(render.PREFIX)]
    assert r.returncode == 0, r.stderr
    assert [e["event"] for e in lines] == ["start", "item", "done"]
    assert (tmp_path / "w.png").exists()


def test_turntable_spins_around_the_model_up_axis():
    import f3d
    e = f3d.Engine.create(True)
    e.scene.add(STL)
    e.options["scene.up_direction"] = [0.0, 0.0, 1.0]
    cam = e.window.camera
    render.apply_view(cam, "isometric", [0, 0, 1])
    h0 = cam.position[2] - cam.focal_point[2]
    for _ in range(9):
        render.orbit(cam, [0, 0, 1], 40.0)
        assert abs(cam.position[2] - cam.focal_point[2] - h0) < 1e-6   # height above stays
    render.orbit(cam, [0, 0, 1], 0.0)
    d = [p - f for p, f in zip(cam.position, cam.focal_point)]
    assert d[0] > 0 and d[1] < 0              # 9 × 40° = full circle: back at front-right
