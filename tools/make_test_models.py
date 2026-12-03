# SPDX-License-Identifier: GPL-3.0-or-later
"""Write small, deliberately asymmetric test models into tests/data/."""
from pathlib import Path


def box(x0, y0, z0, x1, y1, z1):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for a, b, c, d in q:
        yield v[a], v[b], v[c]
        yield v[a], v[c], v[d]


def write_stl(path: Path, tris):
    with path.open("w") as f:
        f.write("solid lblock\n")
        for t in tris:
            f.write(" facet normal 0 0 0\n  outer loop\n")
            for p in t:
                f.write("   vertex %g %g %g\n" % p)
            f.write("  endloop\n endfacet\n")
        f.write("endsolid lblock\n")


def write_vtk_with_arrays(path: Path, n: int = 12):
    """A wavy n x n surface with point data (temperature scalar, velocity vector) and
    cell data (region), for the Data colouring panel."""
    import math
    pts, tris = [], []
    for j in range(n):
        for i in range(n):
            x, y = i * 10.0 / (n - 1), j * 10.0 / (n - 1)
            pts.append((x, y, math.sin(x) * math.cos(y)))
    for j in range(n - 1):
        for i in range(n - 1):
            a, b, c, d = j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i
            tris += [(a, b, c), (a, c, d)]
    with path.open("w") as f:
        f.write("# vtk DataFile Version 3.0\nwavy surface with arrays\nASCII\nDATASET POLYDATA\n")
        f.write(f"POINTS {len(pts)} float\n")
        f.writelines("%g %g %g\n" % p for p in pts)
        f.write(f"POLYGONS {len(tris)} {4 * len(tris)}\n")
        f.writelines("3 %d %d %d\n" % t for t in tris)
        f.write(f"POINT_DATA {len(pts)}\nSCALARS temperature float 1\nLOOKUP_TABLE default\n")
        f.writelines("%g\n" % (20 + 5 * p[2] + p[0]) for p in pts)
        f.write("VECTORS velocity float\n")
        f.writelines("%g %g %g\n" % (math.cos(p[1]), math.sin(p[0]), 0.2) for p in pts)
        f.write("NORMALS normals float\n")  # matcap, normal maps, normal glyphs need them
        for x, y, _ in pts:
            nx, ny = -math.cos(x) * math.cos(y), math.sin(x) * math.sin(y)
            ln = math.sqrt(nx * nx + ny * ny + 1)
            f.write("%g %g %g\n" % (nx / ln, ny / ln, 1 / ln))
        f.write("TEXTURE_COORDINATES uv 2 float\n")  # for the texture settings
        f.writelines("%g %g\n" % (p[0] / 10.0, p[1] / 10.0) for p in pts)
        f.write(f"CELL_DATA {len(tris)}\nSCALARS region int 1\nLOOKUP_TABLE default\n")
        f.writelines("%d\n" % (k * 4 // len(tris)) for k in range(len(tris)))


def write_animated_gltf(path: Path):
    """A cube that slides 2 units along X and back over 2 s (one animation, 'slide')."""
    import base64
    import json
    import struct
    v = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    idx = [i for a, b, c, d in q for i in (a, b, c, a, c, d)]
    times, moves = [0.0, 1.0, 2.0], [(0, 0, 0), (2, 0, 0), (0, 0, 0)]
    pos_b = b"".join(struct.pack("<3f", *p) for p in v)
    idx_b = b"".join(struct.pack("<H", i) for i in idx)
    idx_b += b"\0" * (-len(idx_b) % 4)
    t_b = b"".join(struct.pack("<f", t) for t in times)
    m_b = b"".join(struct.pack("<3f", *m) for m in moves)
    buf = pos_b + idx_b + t_b + m_b
    o1, o2, o3 = len(pos_b), len(pos_b) + len(idx_b), len(pos_b) + len(idx_b) + len(t_b)
    gltf = {
        "asset": {"version": "2.0", "generator": "3dOpenView test models"},
        "scene": 0, "scenes": [{"nodes": [0, 1]}],
        "nodes": [{"mesh": 0, "name": "cube"},
                  {"camera": 0, "name": "top camera", "translation": [1.5, 0.5, 6]}],
        "cameras": [{"type": "perspective", "name": "top",
                     "perspective": {"yfov": 0.8, "znear": 0.1, "zfar": 100}}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
        "animations": [{"name": "slide",
                        "channels": [{"sampler": 0, "target": {"node": 0, "path": "translation"}}],
                        "samplers": [{"input": 2, "output": 3, "interpolation": "LINEAR"}]}],
        "buffers": [{"byteLength": len(buf),
                     "uri": "data:application/octet-stream;base64," + base64.b64encode(buf).decode()}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(pos_b)},
                        {"buffer": 0, "byteOffset": o1, "byteLength": len(idx) * 2},
                        {"buffer": 0, "byteOffset": o2, "byteLength": len(t_b)},
                        {"buffer": 0, "byteOffset": o3, "byteLength": len(m_b)}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 8, "type": "VEC3",
             "min": [0, 0, 0], "max": [1, 1, 1]},
            {"bufferView": 1, "componentType": 5123, "count": len(idx), "type": "SCALAR"},
            {"bufferView": 2, "componentType": 5126, "count": 3, "type": "SCALAR",
             "min": [0.0], "max": [2.0]},
            {"bufferView": 3, "componentType": 5126, "count": 3, "type": "VEC3"}],
    }
    path.write_text(json.dumps(gltf, indent=1))


def write_point_cloud(path: Path, n: int = 400):
    """Points only (no faces), on a spiral, for point size / point sprite settings."""
    import math
    pts = [(math.cos(i * 0.3) * (1 + i / 80), math.sin(i * 0.3) * (1 + i / 80), i / 40)
           for i in range(n)]
    with path.open("w") as f:
        f.write("# vtk DataFile Version 3.0\nspiral point cloud\nASCII\nDATASET POLYDATA\n")
        f.write(f"POINTS {n} float\n")
        f.writelines("%g %g %g\n" % p for p in pts)
        f.write(f"VERTICES {n} {2 * n}\n")
        f.writelines(f"1 {i}\n" for i in range(n))
        f.write(f"POINT_DATA {n}\nSCALARS height float 1\nLOOKUP_TABLE default\n")
        f.writelines("%g\n" % p[2] for p in pts)


def write_volume(path: Path, n: int = 16):
    """A small image volume: a ball of high values, for volume rendering settings."""
    c = (n - 1) / 2
    with path.open("w") as f:
        f.write("# vtk DataFile Version 3.0\nball volume\nASCII\nDATASET STRUCTURED_POINTS\n")
        f.write(f"DIMENSIONS {n} {n} {n}\nORIGIN 0 0 0\nSPACING 1 1 1\n")
        f.write(f"POINT_DATA {n ** 3}\nSCALARS density float 1\nLOOKUP_TABLE default\n")
        for k in range(n):
            for j in range(n):
                f.write(" ".join("%g" % max(0.0, 1 - ((i - c) ** 2 + (j - c) ** 2 + (k - c) ** 2) ** 0.5 / c)
                                 for i in range(n)) + "\n")


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "tests" / "data"
    out.mkdir(parents=True, exist_ok=True)
    tris = [*box(0, 0, 0, 40, 10, 10), *box(0, 0, 10, 10, 10, 30), *box(30, 0, 10, 36, 30, 16)]
    write_stl(out / "lblock.stl", tris)
    write_vtk_with_arrays(out / "wavy_arrays.vtk")
    write_animated_gltf(out / "slide_anim.gltf")
    write_point_cloud(out / "spiral_points.vtk")
    write_volume(out / "ball_volume.vtk")
    for name in ("lblock.stl", "wavy_arrays.vtk", "slide_anim.gltf", "spiral_points.vtk",
                 "ball_volume.vtk"):
        print(out / name)
