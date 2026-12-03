# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate threedopenview/data/f3d_options.json — the single source of truth for options.

Sources, joined here (SPEC 5.1):
  1. the installed libf3d engine at run time: every option name, type, optional flag,
     default value and range domain;
  2. F3D's own documentation for the same release (third_party/f3d-docs-v<ver>/, BSD-3):
     enum values (get_enum_domain crashes in the 4.0.1 Python binding), "on load" flags,
     CLI spellings, the CLI-only application options, and the reference description.

Run: .venv/bin/python tools/gen_catalogue.py [--check]
  --check  regenerate in memory and fail if the committed JSON differs (used by tests/CI).
Exit status is non-zero if the engine and the docs disagree about which options exist.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import f3d

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "third_party" / f"f3d-docs-v{f3d.__version__}"
OUT = ROOT / "threedopenview" / "data" / "f3d_options.json"


# Known mistakes in F3D's own documentation for this release, checked against the engine.
# Each is applied explicitly and reported upstream; nothing is corrected silently.
DOC_ERRATA = {
    "4.0.1": {
        # documented name -> engine name
        "rename": {"render.axes_grid": "render.axes_grid.enable"},
        # documented, but not an engine option in this release (the F3D app handles the
        # CLI flag itself; in 3dOpenView it maps to scene.animation.load_time()).
        "not_engine_options": {"scene.animation.time"},
        # engine options whose doc entry lacks its "CLI:" line
        "cli_missing": {"model.normal_glyphs.enable": ["--normal-glyphs"],
                        "model.normal_glyphs.scale": ["--normal-glyphs-scale"],
                        "ui.filename": ["-n", "--filename"]},
    },
}


def _unescape(s: str) -> str:
    return s.replace("\\<", "<").replace("\\>", ">").strip()


def _body_text(lines: list[str]) -> str:
    """Join a doc section body into paragraphs, dropping images, tables and CLI lines."""
    out, para = [], []
    for ln in lines:
        s = ln.rstrip()
        if s.startswith("#"):  # a sub-heading ends the option's description
            break
        if not s:
            if para:
                out.append(" ".join(para))
                para = []
            continue
        if s.startswith(("CLI:", "|", "![", "<img")):
            continue
        para.append(s.strip())
    if para:
        out.append(" ".join(para))
    return "\n\n".join(out).strip()


def _split_sections(text: str, heading_re: re.Pattern, stop: str | None = None):
    """Yield (match, section_heading, body_lines) for each '### ' option heading."""
    cur, body, section = None, [], None
    for ln in text.splitlines():
        if stop and ln.startswith("## ") and ln[3:].strip() == stop:
            break
        if ln.startswith("## "):
            if cur:
                yield cur, sec_of_cur, body
                cur = None
            section = ln[3:].strip()
            continue
        m = heading_re.match(ln)
        if m:
            if cur:
                yield cur, sec_of_cur, body
            cur, body, sec_of_cur = m, [], section
        elif cur is not None:
            body.append(ln)
    if cur:
        yield cur, sec_of_cur, body


def _attrs(a: str) -> dict:
    d: dict = {}
    m = re.match(r"_(.+?)_", a)
    if m:
        d["doc_type"] = _unescape(m.group(1))
    m = re.search(r"default: `([^`]*)`", a)
    if m:
        d["doc_default"] = m.group(1)
    m = re.search(r"implicit: `([^`]*)`", a)
    if m:
        d["implicit"] = m.group(1)
    if re.search(r"(^|, )optional(,|$)", a):
        d["doc_optional"] = True
    if "**on load**" in a:
        d["on_load"] = True
    m = re.search(r"enum(?:eration)? domain: (.*?)\s*(?:, \*\*|$)", a)
    if m:
        vals = []
        for chunk in re.findall(r"`([^`]*)`", m.group(1)):
            vals += [v.strip() for v in chunk.split(",") if v.strip()]
        d["enum"] = vals
    if "index domain" in a:
        d["index_domain"] = True
    return d


def parse_libf3d_doc(path: Path) -> dict[str, dict]:
    heading = re.compile(r"^### `([a-z0-9_.]+)` \((.*)\)\s*$")
    out = {}
    for m, section, body in _split_sections(path.read_text(encoding="utf-8"), heading, stop="Domains"):
        name = m.group(1)
        d = _attrs(m.group(2))
        d["doc_section"] = section
        cli = []
        for ln in body:
            if ln.startswith("CLI:"):
                cli += re.findall(r"`(--?[a-z0-9-]+)", ln)
        d["cli"] = cli
        d["reference"] = _body_text(body)
        out[name] = d
    return out


def parse_cli_doc(path: Path) -> list[dict]:
    heading = re.compile(r"^### (`-.*?)(?: \((.*)\))?\s*$")
    out = []
    for m, section, body in _split_sections(path.read_text(encoding="utf-8"), heading,
                                            stop="Rendering options precedence"):
        flags = re.findall(r"`([^`]+)`", m.group(1))
        long_ = next((f for f in flags if f.startswith("--")), flags[0])
        name, _, placeholder = long_.partition("=")
        short = next((f for f in flags if re.fullmatch(r"-[A-Za-z]", f)), None)
        d = {"flag": name, "short": short, "placeholder": placeholder or None,
             "section": section, "reference": _body_text(body)}
        d.update(_attrs(m.group(2) or ""))
        out.append(d)
    return out


def runtime_options() -> dict[str, dict]:
    engine = f3d.Engine.create_none()  # keep a reference: options die with the engine
    o = engine.options
    out = {}
    for n in o.get_all_names():
        d = {"type": str(o.get_type(n)).split(".")[-1].lower(), "optional": o.is_optional(n)}
        if o.has_value(n):
            v = o[n]
            d["default"] = list(v) if isinstance(v, (tuple, list)) else v
        if o.has_domain(n):
            style = str(o.get_domain_style(n)).split(".")[-1].lower()
            d["domain"] = style
            if style == "range":
                lo, hi, step = o.get_range_domain(n)
                d["range"] = {"min": lo, "max": hi, "step": step}
        out[n] = d
    return out


def build() -> tuple[dict, list[str]]:
    problems: list[str] = []
    rt = runtime_options()
    lib_doc = parse_libf3d_doc(DOCS / "libf3d-03-OPTIONS.md")
    errata = DOC_ERRATA.get(f3d.__version__, {})
    for old, new in errata.get("rename", {}).items():
        if old in lib_doc and new not in lib_doc:
            lib_doc[new] = lib_doc.pop(old)
            problems.append(f"doc erratum applied: {old} is {new} in the engine (ignored)")
    for n, flags in errata.get("cli_missing", {}).items():
        if n in lib_doc and not lib_doc[n]["cli"]:
            lib_doc[n]["cli"] = flags
            problems.append(f"doc erratum applied: {n} is CLI {flags[-1]} (ignored)")
    for n in errata.get("not_engine_options", set()):
        if lib_doc.pop(n, None) is not None:
            problems.append(f"doc erratum applied: {n} is not an engine option (ignored)")
    cli_doc = parse_cli_doc(DOCS / "03-OPTIONS.md")

    for n in sorted(set(rt) - set(lib_doc)):
        problems.append(f"engine option not in docs: {n}")
    for n in sorted(set(lib_doc) - set(rt)):
        problems.append(f"documented option not in engine {f3d.__version__}: {n} (ignored)")

    cli_to_lib: dict[str, str] = {}
    options = {}
    for n in sorted(rt):
        d = {"name": n, **rt[n], **{k: v for k, v in lib_doc.get(n, {}).items()}}
        if d.get("domain") == "enum" and not d.get("enum"):
            problems.append(f"enum option without documented values: {n}")
        for flag in d.get("cli", []):
            if flag.startswith("--"):
                cli_to_lib[flag] = n
        options[n] = d

    cli = []
    for c in cli_doc:
        c["libf3d"] = cli_to_lib.get(c["flag"])
        cli.append(c)
    flags = {c["flag"] for c in cli}
    for flag, n in sorted(cli_to_lib.items()):
        if flag not in flags:
            problems.append(f"{n} names CLI {flag}, which the CLI docs do not list")

    data = {
        "_comment": "Generated by tools/gen_catalogue.py — do not edit by hand.",
        "mouse": parse_mouse(DOCS / "04-INTERACTIONS.md"),
        "f3d_version": f3d.__version__,
        "docs": f"third_party/f3d-docs-v{f3d.__version__} (F3D documentation, BSD-3-Clause)",
        "libf3d_options": options,
        "cli_options": cli,
    }
    return data, problems


def parse_mouse(path: Path) -> list[str]:
    """F3D's '3D mouse interactions' list, as plain sentences (for the shortcut sheet)."""
    out, inside = [], False
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.startswith("## "):
            inside = ln.strip() == "## 3D mouse interactions"
            continue
        if inside and ln.startswith("- "):
            s = re.sub(r"</?kbd>", "", ln[2:]).replace("_", "")
            out.append(s.strip())
    if not out:
        raise SystemExit(f"no mouse interactions found in {path}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    data, problems = build()
    fatal = [p for p in problems if not p.endswith("(ignored)")]
    for p in problems:
        print(("ERROR: " if p in fatal else "note:  ") + p, file=sys.stderr)
    text = json.dumps(data, indent=1, ensure_ascii=False, sort_keys=False) + "\n"
    if args.check:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("catalogue up to date" if same else "catalogue OUT OF DATE: run tools/gen_catalogue.py")
        return 0 if same and not fatal else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    n_lib, n_cli = len(data["libf3d_options"]), len(data["cli_options"])
    n_map = sum(1 for c in data["cli_options"] if c["libf3d"])
    print(f"wrote {OUT.relative_to(ROOT)}: {n_lib} libf3d options, {n_cli} CLI options "
          f"({n_map} map to libf3d, {n_cli - n_map} CLI-only)")
    return 1 if fatal else 0


if __name__ == "__main__":
    sys.exit(main())
