"""Regenerate the reference sections of the User Guide from the program's own data.

    python docs/tools/gen_reference.py [--check]

docs/user-guide/USER_GUIDE.md holds marked blocks:

    <!-- BEGIN GENERATED: options -->
    ...
    <!-- END GENERATED: options -->

Each block is rebuilt from the option catalogue (F3D's facts + our help text), F3D's key
bindings and readers, the menus, the built-in presets and the program's command line, so
the reference cannot drift from the code. With --check, exit 1 if the guide is out of date
(the test suite runs this).
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

GUIDE = ROOT / "docs" / "user-guide" / "USER_GUIDE.md"
BLOCK = re.compile(r"(<!-- BEGIN GENERATED: (?P<name>[\w-]+) -->\n)(?P<body>.*?)"
                   r"(<!-- END GENERATED: (?P=name) -->)", re.S)

MODE_WORDS = {
    "engine": "live",
    "live": "live",
    "action": "shows information",
    "command": "command only",
    "special": "in pasted commands and settings files",
}


def cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def code(text) -> str:
    t = str(text)
    tick = "``" if "`" in t else "`"
    pad = " " if t.startswith("`") or t.endswith("`") else ""
    return f"{tick}{pad}{t}{pad}{tick}"


def md_inline(text: str) -> str:
    """Our help text uses `code` and _emphasis_: already Markdown; join wrapped lines."""
    paras = [" ".join(ln.strip() for ln in p.splitlines() if ln.strip())
             for p in re.split(r"\n\s*\n", text.strip())]
    out = []
    for p in paras:
        if p.startswith("- "):
            out.append("\n".join("- " + x.strip() for x in p[2:].split(" - ")))
        else:
            out.append(p)
    return "\n\n".join(out)


def default_text(s) -> str:
    from threedopenview.values import format_value
    if s.key == "scene.up_direction":
        return "+Z for most files, +Y for glTF/GLB, USD, FBX, VRM, VRML/X3D, COLLADA and OBJ"
    if s.default in (None, "", []):
        return "not set (the model's own value is used)" if s.optional else ""
    try:
        if s.libf3d:
            return format_value(s.type, s.default)
    except Exception:  # noqa: BLE001
        pass
    return str(s.default)


# --- blocks -----------------------------------------------------------------------------------

def gen_options() -> str:
    from threedopenview import catalogue
    from threedopenview.controller import COMMAND_ONLY_WHERE, setting_mode
    out = []
    for panel, groups in catalogue.by_panel("expert").items():
        n = sum(len(v) for v in groups.values())
        out.append(f"### {catalogue.PANELS[panel]} panel ({n} settings)\n")
        for group, items in groups.items():
            out.append(f"#### {catalogue.PANELS[panel]} › {group}\n")
            for s in items:
                mode = setting_mode(s)
                facts = [f"*{catalogue.LEVEL_LABELS[s.level]}*"]
                if s.cli:
                    facts.append(" ".join(code(c) for c in s.cli))
                if s.libf3d:
                    facts.append(f"engine option {code(s.libf3d)}")
                if s.enum:
                    facts.append("choices " + ", ".join(code(v) for v in s.enum))
                if s.range:
                    r = s.range
                    facts.append(f"range {r['min']:g} to {r['max']:g}")
                d = default_text(s)
                if d:
                    facts.append(f"default {code(d) if not d.startswith(('not set', '+Z for')) else d}")
                how = MODE_WORDS[mode]
                if mode == "command":
                    how += f" (used by {COMMAND_ONLY_WHERE.get(s.key, 'the f3d command')})"
                if s.on_load:
                    how += "; takes effect when the file is (re)loaded"
                facts.append(how)
                out.append(f"**{s.label}** — {s.tip}\\\n" + " · ".join(facts) + "\n")
                if s.help:
                    out.append(md_inline(s.help) + "\n")
    return "\n".join(out)


def _window():
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication

    from threedopenview.app import MainWindow, set_default_surface_format
    if QApplication.instance() is None:
        set_default_surface_format()
    app = QApplication.instance() or QApplication([])
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / "3dopenview-gen-reference.ini"
    win = MainWindow(QSettings(str(tmp), QSettings.Format.IniFormat))
    return app, win


def f3d_bindings() -> list[tuple[str, list[tuple[str, str]]]]:
    """F3D's key bindings, from an offscreen engine after one render (FINDINGS #5)."""
    import f3d
    eng = f3d.Engine.create(True)
    eng.window.size = (64, 64)
    eng.window.render()
    it = eng.interactor
    groups = []
    for g in it.get_bind_groups():
        groups.append((g, [(b.format(), it.get_binding_documentation(b)[0])
                           for b in it.get_binds_for_group(g)]))
    return groups


def gen_shortcuts() -> str:
    from threedopenview import catalogue
    from threedopenview.help_ui import app_shortcuts
    _app, win = _window()
    mine = app_shortcuts(win)
    win.deleteLater()
    taken = {k for k, _ in mine}
    out = ["#### 3dOpenView's menu shortcuts\n", "| Key | Command |", "|---|---|"]
    out += [f"| {code(k)} | {cell(t)} |" for k, t in mine]
    out.append("\n#### Mouse in the 3D view (from F3D)\n")
    out += [f"- {m}" for m in catalogue.f3d_facts()["mouse"]]
    out.append("\n#### Keys in the 3D view (from F3D)\n")
    out.append("Click the 3D view first so that it has the keyboard. `Any+` means the key "
               "works with or without Shift, Ctrl or Alt.\n")
    for g, rows in f3d_bindings():
        out += [f"\n**{g}**\n", "| Key | What it does |", "|---|---|"]
        for k, doc in rows:
            note = " *(3dOpenView's menu command wins)*" if k in taken else ""
            out.append(f"| {code(k)} | {cell(doc)}{note} |")
    return "\n".join(out) + "\n"


def gen_formats() -> str:
    import f3d

    from threedopenview import integration as ig
    viewer = {t.ext for t in ig.file_types()}
    rows = []
    for r in sorted(f3d.Engine.get_readers_info(), key=lambda r: r.description.lower()):
        exts = sorted({e.lower().lstrip(".") for e in r.extensions})
        offered = [e for e in exts if e in viewer]
        rows.append(f"| {cell(r.description)} | {', '.join(code('.' + e) for e in exts)} | "
                    f"{code(r.name)} | {cell(r.plugin_name)} | "
                    f"{', '.join('.' + e for e in offered) if offered else '—'} |")
    head = ["| Format | Extensions | Reader | Plugin | Offered as default viewer for |",
            "|---|---|---|---|---|"]
    return (f"{len(rows)} readers in this build (F3D {f3d.__version__}).\n\n"
            + "\n".join(head + rows) + "\n")


def gen_cli() -> str:
    from threedopenview.app import build_parser
    import argparse
    out = ["| Switch | What it does |", "|---|---|"]
    for a in build_parser()._actions:
        if a.help == argparse.SUPPRESS:
            continue
        if a.option_strings:
            name = ", ".join(a.option_strings)
            if a.metavar:
                name += f" {a.metavar}" if a.nargs != "?" else f" [{a.metavar}]"
            elif a.choices:
                name += " {" + ",".join(a.choices) + "}"
        else:
            name = "FILE … / FOLDER …"
        out.append(f"| {code(name)} | {cell(a.help[0].upper() + a.help[1:])}. |")
    return "\n".join(out) + "\n"


def gen_presets() -> str:
    from threedopenview import config
    out = []
    for name, path, builtin in config.list_presets(user_dir=ROOT / "nonexistent"):
        if not builtin:
            continue
        opts = json.loads(path.read_text(encoding="utf-8"))[0]["options"]
        out.append(f"**{name}**: " + ", ".join(
            code(f"{k}={'true' if v is True else 'false' if v is False else v}")
            for k, v in opts.items()) + "\n")
    return "\n".join(out)


GENERATORS = {"options": gen_options, "shortcuts": gen_shortcuts, "formats": gen_formats,
              "cli": gen_cli, "presets": gen_presets}


def regenerate(text: str) -> str:
    found = set()

    def sub(m):
        name = m.group("name")
        if name not in GENERATORS:
            raise SystemExit(f"unknown generated block: {name}")
        found.add(name)
        return m.group(1) + GENERATORS[name]().rstrip() + "\n" + m.group(4)

    new = BLOCK.sub(sub, text)
    missing = set(GENERATORS) - found
    if missing:
        raise SystemExit(f"guide lacks generated blocks: {', '.join(sorted(missing))}")
    return new


def main(argv: list[str]) -> int:
    old = GUIDE.read_text(encoding="utf-8")
    new = regenerate(old)
    if "--check" in argv:
        if new != old:
            print("User Guide reference OUT OF DATE: run docs/tools/gen_reference.py")
            return 1
        print("User Guide reference up to date")
        return 0
    if new != old:
        GUIDE.write_text(new, encoding="utf-8")
        print(f"updated {GUIDE.relative_to(ROOT)}")
    else:
        print("no change")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
