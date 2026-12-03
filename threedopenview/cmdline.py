# SPDX-License-Identifier: GPL-3.0-or-later
"""Reading an `f3d …` command (SPEC F-4, the "paste a command" direction).

Follows F3D's command-line rules (third_party/f3d-docs-v4.0.1/03-OPTIONS.md, cxxopts):

- `--flag=value` always works; `--flag value` works for flags that take a value and have
  no implicit value — the next word is taken even when it starts with '-' (`--up -Y`). Bool flags and flags with an implicit value (`--anti-aliasing` alone
  means `fxaa`) only take a value after `=`.
- Short flags: `-e`, `-s scivis`, `-sscivis`; bool short flags can be grouped (`-xge`).
- `-D name=value` / `--define=name=value` sets a libf3d option by name; `-R name` resets it.
- Words that are not options are files; `--` ends the options.

Pure logic: values stay text, for F3D's own parser (or the controller) to interpret.
"""
from __future__ import annotations

import shlex
from dataclasses import dataclass, field
from pathlib import PurePath

from . import catalogue

# Flags that are actions, not state: accepted in a pasted command but not applied.
ACTION_FLAGS = {"--help", "--version", "--list-readers", "--list-bindings",
                "--list-rendering-backends", "--list-video-encoders", "--scan-plugins"}


class CommandError(ValueError):
    pass


@dataclass
class ParsedCommand:
    values: list[tuple[str, str]] = field(default_factory=list)  # (setting key, text)
    resets: list[str] = field(default_factory=list)              # libf3d names (-R)
    files: list[str] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)             # ignored action flags
    problems: list[str] = field(default_factory=list)            # unknown / malformed


@dataclass(frozen=True)
class FlagInfo:
    key: str               # setting key (libf3d name or CLI flag)
    flag: str              # long form
    takes_separate: bool   # may take its value from the next word
    implicit: str | None   # value when given without one


def _flag_table() -> tuple[dict[str, FlagInfo], dict[str, FlagInfo]]:
    by_key = {s.key: s for s in catalogue.settings()}
    lib_by_flag = {}
    for s in by_key.values():
        if s.libf3d:
            for f in s.cli:
                lib_by_flag[f] = s.key
    longs, shorts = {}, {}
    for c in catalogue.f3d_facts()["cli_options"]:
        flag = c["flag"]
        key = c.get("libf3d") or lib_by_flag.get(flag) or flag
        is_bool = c.get("doc_type") == "bool"
        implicit = c.get("implicit") or ("true" if is_bool else None)
        action = flag in ACTION_FLAGS or c.get("doc_type") is None
        info = FlagInfo(key, flag, not (implicit or action), implicit if not action else "true")
        longs[flag] = info
        if c.get("short"):
            shorts[c["short"]] = info
    # libf3d options whose CLI flag only appears in their own doc entry (DOC_ERRATA)
    for f, key in lib_by_flag.items():
        if f.startswith("--") and f not in longs:
            s = by_key[key]
            longs[f] = FlagInfo(key, f, s.type != "bool", "true" if s.type == "bool" else None)
        elif len(f) == 2 and f not in shorts and f[0] == "-":
            shorts[f] = longs.get(by_key[key].cli_flag) or FlagInfo(
                key, f, by_key[key].type != "bool", "true" if by_key[key].type == "bool" else None)
    return longs, shorts


_TABLES: tuple | None = None


def tables():
    global _TABLES
    if _TABLES is None:
        _TABLES = _flag_table()
    return _TABLES


def split_command(text: str) -> list[str]:
    try:
        words = shlex.split(text.strip(), posix=True)
    except ValueError as exc:  # unbalanced quotes
        raise CommandError(f"Could not read the command: {exc}") from exc
    if words and PurePath(words[0]).stem.lower() in ("f3d", "f3d-console"):
        words = words[1:]
    return words


def parse(text: str) -> ParsedCommand:
    longs, shorts = tables()
    lib_names = set(catalogue.f3d_facts()["libf3d_options"])
    words = split_command(text)
    out = ParsedCommand()
    i = 0

    def take_value(info: FlagInfo, given: str | None, shown: str) -> str | None:
        nonlocal i
        if given is not None:
            return given
        if info.implicit is not None:
            return info.implicit
        if info.takes_separate and i + 1 < len(words):
            i += 1  # taken even if it starts with '-' (checked with f3d: --up -Y works)
            return words[i]
        out.problems.append(f"{shown} needs a value")
        return None

    def add(info: FlagInfo, value: str | None):
        if value is None:
            return
        if info.flag in ACTION_FLAGS:
            out.actions.append(info.flag)
        elif info.flag == "--input":
            out.files.append(value)
        else:
            out.values.append((info.key, value))

    def define(arg: str | None, shown: str):
        if not arg or "=" not in arg:
            out.problems.append(f"{shown} needs name=value")
            return
        name, value = arg.split("=", 1)
        if name not in lib_names:
            out.problems.append(f"{shown}: unknown libf3d option {name!r}")
        else:
            out.values.append((name, value))

    def reset(arg: str | None, shown: str):
        if not arg:
            out.problems.append(f"{shown} needs an option name")
        elif arg not in lib_names:
            out.problems.append(f"{shown}: unknown libf3d option {arg!r}")
        else:
            out.resets.append(arg)

    only_files = False
    while i < len(words):
        w = words[i]
        if only_files or not w.startswith("-") or w == "-":
            out.files.append(w)
        elif w == "--":
            only_files = True
        elif w.startswith("--"):
            name, eq, given = w.partition("=")
            given = given if eq else None
            if name == "--define":
                if given is None and i + 1 < len(words):
                    i += 1
                    given = words[i]
                define(given, name)
            elif name == "--reset":
                if given is None and i + 1 < len(words):
                    i += 1
                    given = words[i]
                reset(given, name)
            elif name in longs:
                add(longs[name], take_value(longs[name], given, name))
            else:
                out.problems.append(f"unknown option {name}")
        else:  # short flag(s)
            letter, rest = w[:2], w[2:]
            if letter in ("-D", "-R"):
                arg = rest or (words[i + 1] if i + 1 < len(words) else None)
                if not rest and arg is not None:
                    i += 1
                (define if letter == "-D" else reset)(arg, letter)
            elif letter not in shorts:
                out.problems.append(f"unknown option {letter}")
            else:
                info = shorts[letter]
                if rest.startswith("="):
                    add(info, rest[1:])
                elif rest and info.takes_separate:
                    add(info, rest)          # -sscivis
                elif rest:                   # grouped bool flags: -xge
                    add(info, take_value(info, None, letter))
                    for ch in rest:
                        sub = shorts.get("-" + ch)
                        if sub is None:
                            out.problems.append(f"unknown option -{ch} (in {w})")
                        elif sub.takes_separate:
                            out.problems.append(f"-{ch} needs a value; it cannot be grouped in {w}")
                        else:
                            add(sub, sub.implicit)
                else:
                    add(info, take_value(info, None, letter))
        i += 1
    return out
