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


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "tests" / "data"
    out.mkdir(parents=True, exist_ok=True)
    tris = [*box(0, 0, 0, 40, 10, 10), *box(0, 0, 10, 10, 10, 30), *box(30, 0, 10, 36, 30, 16)]
    write_stl(out / "lblock.stl", tris)
    print(out / "lblock.stl")
