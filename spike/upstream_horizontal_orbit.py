# SPDX-License-Identifier: GPL-3.0-or-later
"""Standalone libf3d reproducer (no Qt) for upstream: a purely horizontal mouse orbit
injected with interactor.trigger_* moves the camera but the next render still shows the
old viewpoint. Seen with f3d 3.4.1, 4.0.0 and 4.0.1 (PyPI wheels, Linux, offscreen).

Usage: python upstream_horizontal_orbit.py MODEL   -> prints whether the render is correct
"""
import hashlib
import sys

import f3d


def engine(model):
    e = f3d.Engine.create(True)
    e.window.size = (400, 300)
    e.scene.add(model)
    e.window.render()
    return e


def digest(w):
    return hashlib.md5(bytes(w.render_to_image().content)).hexdigest()


def main(model):
    e = engine(model)
    it = e.interactor
    it.trigger_mouse_position(200, 150)
    it.trigger_mouse_button(it.InputAction.PRESS, it.MouseButton.LEFT)
    for i in range(1, 21):                       # 100 px purely horizontal drag
        it.trigger_mouse_position(200 + 5 * i, 150)
        it.trigger_event_loop(0.016)
    it.trigger_mouse_button(it.InputAction.RELEASE, it.MouseButton.LEFT)
    it.trigger_event_loop(0.016)
    e.window.render()
    got, state = digest(e.window), e.window.camera.state

    ref = engine(model)                           # same camera state, set through the API
    ref.window.camera.state = state
    ref.window.render()
    ok = got == digest(ref.window)
    print(f"f3d {f3d.__version__}: camera moved to {tuple(round(v, 2) for v in state.position)}; "
          f"render matches that camera: {ok}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
