# SPDX-License-Identifier: GPL-3.0-or-later
"""The option catalogue: F3D's facts (generated JSON) joined with our help text (TOML).

One `Setting` per thing a user can set. Its key is the libf3d option name when the
engine has the option, otherwise the F3D command-line flag (application-level options
such as --output or --camera-position).
"""
from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass, field
from functools import cache
from importlib import resources

LEVELS = ("basic", "standard", "expert")
LEVEL_LABELS = {"basic": "Basic", "standard": "Standard", "expert": "Expert"}

# Panel order and titles; file names in help/en/ are the panel ids.
PANELS = {
    "view": "View",
    "look": "Look",
    "lighting": "Lighting & Effects",
    "coloring": "Data colouring",
    "animation": "Animation",
    "files": "Files & Readers",
    "advanced": "Advanced",
}

REQUIRED_FIELDS = ("label", "tip", "level", "group")


@dataclass(frozen=True)
class Setting:
    key: str                      # libf3d name, or CLI flag for CLI-only options
    panel: str
    group: str
    label: str
    tip: str
    level: str
    help: str = ""                # our long help (required at basic level)
    reference: str = ""           # F3D's own description (BSD-3, shown with attribution)
    libf3d: str | None = None     # engine option name, if any
    cli: tuple[str, ...] = ()     # CLI spellings, long first
    type: str = ""                # engine type (bool, double, color …) or CLI doc type
    default: object = None
    optional: bool = False
    on_load: bool = False         # takes effect only when a file is (re)loaded
    enum: tuple[str, ...] = ()
    range: dict | None = None     # {"min", "max", "step"}
    extra: dict = field(default_factory=dict, compare=False)

    def visible_at(self, level: str) -> bool:
        return LEVELS.index(self.level) <= LEVELS.index(level)

    @property
    def cli_flag(self) -> str | None:
        longs = [c for c in self.cli if c.startswith("--")]
        return longs[0] if longs else None


def _data_text(*parts: str) -> str:
    return resources.files("threedopenview").joinpath(*parts).read_text(encoding="utf-8")


@cache
def f3d_facts() -> dict:
    return json.loads(_data_text("data", "f3d_options.json"))


@cache
def help_entries(lang: str = "en") -> dict[str, dict]:
    """key -> help dict (with 'panel' added). Raises on a key defined in two panels."""
    out: dict[str, dict] = {}
    for panel in PANELS:
        for key, entry in tomllib.loads(_data_text("help", lang, f"{panel}.toml")).items():
            if key in out:
                raise ValueError(f"help key {key!r} defined in both {out[key]['panel']} and {panel}")
            out[key] = {**entry, "panel": panel}
    return out


def setting_keys() -> list[str]:
    """Every key that must have help: all engine options + CLI options with no engine twin."""
    facts = f3d_facts()
    keys = list(facts["libf3d_options"])
    keys += [c["flag"] for c in facts["cli_options"] if not c["libf3d"]]
    return keys


def coverage(lang: str = "en") -> dict[str, list[str]]:
    """Problems between F3D's options and our help. All lists empty = full coverage."""
    helps = help_entries(lang)
    keys = setting_keys()
    missing = [k for k in keys if k not in helps]
    stale = [k for k in helps if k not in set(keys)]
    incomplete, bad_level, no_long_help = [], [], []
    for k, h in helps.items():
        if any(not str(h.get(f, "")).strip() for f in REQUIRED_FIELDS):
            incomplete.append(k)
        if h.get("level") not in LEVELS:
            bad_level.append(k)
        elif h["level"] == "basic" and not str(h.get("help", "")).strip():
            no_long_help.append(k)
    return {"missing": missing, "stale": stale, "incomplete": incomplete,
            "bad_level": bad_level, "basic_without_help": no_long_help}


@cache
def settings(lang: str = "en") -> tuple[Setting, ...]:
    facts = f3d_facts()
    helps = help_entries(lang)
    cli_by_flag = {c["flag"]: c for c in facts["cli_options"]}
    out = []
    for key in setting_keys():
        h = helps.get(key)
        if h is None:
            continue  # reported by coverage(); the GUI still starts
        if key in facts["libf3d_options"]:
            o = facts["libf3d_options"][key]
            cli = sorted(o.get("cli", []), key=lambda f: not f.startswith("--"))
            s = Setting(key=key, panel=h["panel"], group=h["group"], label=h["label"],
                        tip=h["tip"], level=h["level"], help=h.get("help", "").strip(),
                        reference=o.get("reference", ""), libf3d=key, cli=tuple(cli),
                        type=o["type"], default=o.get("default"), optional=o["optional"],
                        on_load=bool(o.get("on_load")), enum=tuple(o.get("enum", ())),
                        range=o.get("range"))
        else:
            c = cli_by_flag[key]
            cli = (key,) + ((c["short"],) if c.get("short") else ())
            s = Setting(key=key, panel=h["panel"], group=h["group"], label=h["label"],
                        tip=h["tip"], level=h["level"], help=h.get("help", "").strip(),
                        reference=c.get("reference", ""), cli=cli,
                        type=c.get("doc_type", "action"), default=c.get("doc_default"),
                        extra={"placeholder": c.get("placeholder"),
                               "implicit": c.get("implicit"), "section": c["section"]})
        out.append(s)
    return tuple(out)


def by_panel(level: str = "expert", lang: str = "en") -> dict[str, dict[str, list[Setting]]]:
    """panel -> group -> settings visible at `level`, in catalogue file order."""
    order = {k: i for i, k in enumerate(help_entries(lang))}
    out: dict[str, dict[str, list[Setting]]] = {p: {} for p in PANELS}
    for s in sorted(settings(lang), key=lambda s: order[s.key]):
        if s.visible_at(level):
            out[s.panel].setdefault(s.group, []).append(s)
    return out
