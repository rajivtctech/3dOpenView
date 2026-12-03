# SPDX-License-Identifier: GPL-3.0-or-later
"""M4 exit check (SPEC §8): a 50-model batch completes, and a batch can be cancelled."""
import shutil
import time
from pathlib import Path

from threedopenview import render
from threedopenview.render_ui import RenderRunner

DATA = Path(__file__).parent / "data"
SOURCES = ["lblock.stl", "wavy_arrays.vtk", "spiral_points.vtk", "slide_anim.gltf"]


def fifty_models(folder: Path) -> list[str]:
    out = []
    for i in range(50):
        src = DATA / SOURCES[i % len(SOURCES)]
        dst = folder / f"model_{i:02d}{src.suffix}"
        shutil.copy(src, dst)
        if src.suffix == ".gltf":      # the glTF refers to its buffer file by name
            for extra in DATA.glob(src.stem + "*.bin"):
                shutil.copy(extra, folder / extra.name)
        out.append(str(dst))
    return out


def job_for(models, out_dir, **kw):
    items = [{"files": [m], "out": n} for m, n in zip(models, render.output_names(models))]
    return render.make_job(items, options={"render.show_edges": True}, out_dir=out_dir,
                           view="isometric", **kw)


def run_until(qapp, runner, stop=lambda: False, limit=300):
    done = []
    runner.finished.connect(done.append)
    end = time.monotonic() + limit
    while not done and time.monotonic() < end:
        qapp.processEvents()
        if runner.proc:
            runner.proc.waitForReadyRead(20)
        if stop():
            runner.cancel()
    for _ in range(5):
        qapp.processEvents()
    assert done, "the batch did not finish in time"
    return done[0]


def test_fifty_model_batch_completes(qapp, tmp_path):
    models = fifty_models(tmp_path)
    out = tmp_path / "out"
    runner = RenderRunner()
    seen = []
    runner.progress.connect(lambda d, n, ev: seen.append(d))
    t0 = time.monotonic()
    runner.start(job_for(models, out, size=(200, 150)))
    s = run_until(qapp, runner)
    assert s["errors"] == [] and not s["cancelled"]
    assert s["done"] == s["total"] == 50 and len(s["outputs"]) == 50
    assert seen == list(range(1, 51))                   # progress for every model, in order
    assert len(list(out.glob("*.png"))) == 50
    print(f"\n50-model batch: {time.monotonic() - t0:.1f} s")


def test_batch_can_be_cancelled(qapp, tmp_path):
    models = fifty_models(tmp_path)
    out = tmp_path / "out"
    runner = RenderRunner()
    runner.start(job_for(models, out, size=(640, 480), turntable=8))
    t = {}

    def stop():
        if runner.done >= 3 and "at" not in t:
            t["at"] = time.monotonic()
            return True
        return False

    s = run_until(qapp, runner, stop)
    assert s["cancelled"] and 3 <= s["done"] < 50
    assert time.monotonic() - t["at"] < 3                 # stops promptly
    assert not runner.running
    assert not list(out.glob("*.part"))                   # no half-written image left
    assert all(Path(p).stat().st_size > 0 for p in s["outputs"])
