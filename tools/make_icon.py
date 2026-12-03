# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the 3dOpenView icon (an isometric cube with an orbit ring) as PNG sizes and an ICO.

    python tools/make_icon.py        # writes threedopenview/data/icons/
"""
import math
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QGuiApplication, QImage, QPainter, QPen, QPolygonF

OUT = Path(__file__).resolve().parent.parent / "threedopenview" / "data" / "icons"
SIZES = (16, 24, 32, 48, 64, 128, 256)


def draw(size: int) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = size / 256.0
    p.scale(s, s)
    # rounded tile
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#1d2733"))
    p.drawRoundedRect(8, 8, 240, 240, 44, 44)
    # cube: centre, half-size, isometric projection
    c, r = QPointF(128, 136), 62.0
    dx, dy = r * math.cos(math.radians(30)), r * 0.5
    top = QPointF(c.x(), c.y() - r)
    left, right = QPointF(c.x() - dx, c.y() - dy), QPointF(c.x() + dx, c.y() - dy)
    bl, br = QPointF(c.x() - dx, c.y() + dy), QPointF(c.x() + dx, c.y() + dy)
    bottom = QPointF(c.x(), c.y() + r)
    faces = [([top, right, c, left], "#5fb3ff"),       # top
             ([left, c, bottom, bl], "#2f7fd0"),       # left
             ([c, right, br, bottom], "#e0a030")]      # right (the warm "highlight")
    edge = QPen(QColor("#0e141b"), 5)
    edge.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    for pts, col in faces:
        p.setBrush(QColor(col))
        p.setPen(edge)
        p.drawPolygon(QPolygonF(pts))
    # orbit ring around the cube
    ring = QPen(QColor("#f2f2f2"), 9)
    ring.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(ring)
    p.setBrush(QBrush())
    p.save()
    p.translate(128, 140)
    p.rotate(-18)
    p.drawArc(-92, -30, 184, 60, 200 * 16, 300 * 16)
    p.restore()
    p.end()
    return img


def main() -> int:
    QGuiApplication(sys.argv[:1])
    OUT.mkdir(parents=True, exist_ok=True)
    for n in SIZES:
        draw(n).save(str(OUT / f"3dopenview-{n}.png"))
    draw(256).save(str(OUT / "3dopenview.png"))
    try:  # a multi-size ICO for Windows Explorer; Pillow is a build-time tool only
        from PIL import Image
        imgs = [Image.open(OUT / f"3dopenview-{n}.png") for n in SIZES]
        imgs[-1].save(OUT / "3dopenview.ico", sizes=[i.size for i in imgs],
                      append_images=imgs[:-1])
    except ImportError:
        draw(256).save(str(OUT / "3dopenview.ico"))  # Qt: one 256 px image only
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
