# SPDX-License-Identifier: GPL-3.0-or-later
"""The User Guide (SPEC M6): its generated reference is current, its pictures exist, and it
covers every panel and every setting."""
import os
import re
import subprocess
import sys
from pathlib import Path

from threedopenview import catalogue

ROOT = Path(__file__).resolve().parent.parent
GUIDE_DIR = ROOT / "docs" / "user-guide"
GUIDE = (GUIDE_DIR / "USER_GUIDE.md").read_text(encoding="utf-8")


def test_generated_reference_is_current():
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
    r = subprocess.run([sys.executable, str(ROOT / "docs" / "tools" / "gen_reference.py"),
                        "--check"], capture_output=True, text=True, env=env, timeout=300)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]


def test_pictures_exist_and_are_all_used():
    used = set(re.findall(r"\]\((images/[^)]+\.png)\)", GUIDE))
    assert used, "the guide shows no pictures"
    missing = [p for p in used if not (GUIDE_DIR / p).exists()]
    assert not missing, missing
    have = {f"images/{p.name}" for p in (GUIDE_DIR / "images").glob("*.png")}
    assert have == used, f"unused pictures: {sorted(have - used)}"


def test_every_panel_has_a_chapter_and_every_setting_is_listed():
    for title in catalogue.PANELS.values():
        assert f"## " in GUIDE and re.search(rf"^## \d+\. The {re.escape(title)} panel$", GUIDE,
                                             re.M), title
    for s in catalogue.settings():
        assert f"**{s.label}** — " in GUIDE, s.label
