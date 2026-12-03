# SPDX-License-Identifier: GPL-3.0-or-later
"""File groups: what F3D's --multi-file-mode, --multi-file-regex and --recursive-dir-add do.

Pure logic (no Qt, no engine) so it is easy to test. A *group* is a list of files shown
together; the viewer steps through groups with Next / Previous.
"""
from __future__ import annotations

import re
from pathlib import Path

MODES = ("single", "all", "dir")


def expand(paths, extensions: set[str], recursive: bool = False) -> list[Path]:
    """Files given directly are kept as given; folders contribute their model files
    (those with a known extension), sorted, optionally recursing."""
    out: list[Path] = []
    for p in map(Path, paths):
        if p.is_dir():
            it = p.rglob("*") if recursive else p.iterdir()
            out += sorted(f for f in it if f.is_file() and f.suffix.lower() in extensions)
        else:
            out.append(p)
    seen, uniq = set(), []
    for f in out:
        if f not in seen:
            seen.add(f)
            uniq.append(f)
    return uniq


def regex_key(name: str, pattern: str) -> str | None:
    """F3D: captured groups are replaced with '*', so part1/part2 share 'part*'."""
    m = re.search(pattern, name)
    if not m or not m.groups():
        return None
    out, last = [], 0
    for i in range(1, len(m.groups()) + 1):
        if m.start(i) < 0:
            continue
        out.append(name[last:m.start(i)])
        out.append("*")
        last = m.end(i)
    out.append(name[last:])
    return "".join(out)


def group(files: list[Path], mode: str = "single", regex: str | None = None) -> list[list[Path]]:
    if mode not in MODES:
        raise ValueError(f"multi-file mode must be one of {MODES}")
    if not files:
        return []
    if mode == "all":
        return [list(files)]
    keyed: dict[str, list[Path]] = {}
    for f in files:
        if mode == "dir":
            key = str(f.parent)
        else:
            key = None
            if regex:
                rk = regex_key(f.name, regex)
                key = str(f.parent / rk) if rk else None
            key = key or str(f)
        keyed.setdefault(key, []).append(f)
    return list(keyed.values())


def size_ok(path: Path, max_mib: float | None) -> bool:
    if max_mib is None or max_mib < 0:
        return True
    try:
        return path.stat().st_size <= max_mib * 1024 * 1024
    except OSError:
        return True  # let the reader report the real problem
