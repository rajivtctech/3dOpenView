# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path

import pytest

from threedopenview import files

EXT = {".stl", ".obj"}


@pytest.fixture
def tree(tmp_path):
    for rel in ("a/part1.stl", "a/part2.stl", "a/other.stl", "a/notes.txt", "a/sub/deep.obj",
                "b/x.obj"):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"x" * 10)
    return tmp_path


def names(groups):
    return [[f.name for f in g] for g in groups]


def test_expand_folder_keeps_models_only(tree):
    assert [f.name for f in files.expand([tree / "a"], EXT)] == ["other.stl", "part1.stl", "part2.stl"]


def test_expand_recursive(tree):
    assert "deep.obj" in [f.name for f in files.expand([tree / "a"], EXT, recursive=True)]


def test_expand_dedupes(tree):
    f = tree / "b/x.obj"
    assert files.expand([f, f, tree / "b"], EXT) == [f]


def test_single_mode_one_group_per_file(tree):
    found = files.expand([tree / "a"], EXT)
    assert names(files.group(found, "single")) == [["other.stl"], ["part1.stl"], ["part2.stl"]]


def test_all_mode(tree):
    found = files.expand([tree / "a", tree / "b"], EXT)
    assert len(files.group(found, "all")) == 1


def test_dir_mode(tree):
    found = files.expand([tree / "a", tree / "b"], EXT)
    assert names(files.group(found, "dir")) == [["other.stl", "part1.stl", "part2.stl"], ["x.obj"]]


def test_regex_groups_like_f3d(tree):
    found = files.expand([tree / "a"], EXT)
    assert names(files.group(found, "single", r"part(\d+)")) == [["other.stl"], ["part1.stl", "part2.stl"]]
    assert files.regex_key("part12.stl", r"part(\d+)") == "part*.stl"


def test_bad_mode():
    with pytest.raises(ValueError):
        files.group([Path("x")], "bogus")


def test_size_limit(tree):
    f = tree / "b/x.obj"
    assert files.size_ok(f, None) and files.size_ok(f, 1)
    assert not files.size_ok(f, 5 / (1024 * 1024))
