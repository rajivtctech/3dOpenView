# SPDX-License-Identifier: GPL-3.0-or-later
"""Values ⇄ F3D text, following F3D's parsing rules (third_party/.../08-PARSING.md).

Parsing text is left to F3D itself (`interactor.trigger_command("set name 'text'")`), so
3dOpenView never disagrees with F3D about what a string means. Formatting — for the
command bar and for text boxes — is done here, matching F3D's own formatting rules.
"""
from __future__ import annotations

import math

def fmt_number(v) -> str:
    """Doubles without a trailing '.0' when integral (F3D rule); compact otherwise."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    v = float(v)
    if math.isfinite(v) and v == int(v):
        return str(int(v))
    return f"{v:.6g}"


def fmt_color(rgb) -> str:
    """#RRGGBB when every channel is a multiple of 1/255 (F3D rule), else 'r,g,b'."""
    chans = [float(c) for c in rgb]
    if all(0 <= c <= 1 and abs(c * 255 - round(c * 255)) < 1e-6 for c in chans):
        return "#" + "".join(f"{round(c * 255):02x}" for c in chans)
    return ",".join(fmt_number(c) for c in chans)


def fmt_direction(vec) -> str:
    """'±X±Y±Z' form when every component is -1, 0 or 1 (F3D rule), else 'x,y,z'."""
    comps = [float(c) for c in vec]
    if all(c in (-1.0, 0.0, 1.0) for c in comps) and any(comps):
        return "".join(("+" if c > 0 else "-") + ax for c, ax in zip(comps, "XYZ") if c)
    return ",".join(fmt_number(c) for c in comps)


def format_value(type_: str, value) -> str:
    """Format a value of an F3D option type the way F3D would print it."""
    t = type_.lower().replace("vector<", "").replace(">", "_vector")
    if value is None:
        return ""
    if t == "bool":
        return "true" if value else "false"
    if t == "color":
        return fmt_color(value)
    if t == "direction":
        return fmt_direction(value) if not isinstance(value, str) else value
    if isinstance(value, (list, tuple)):
        return ",".join(fmt_number(v) if not isinstance(v, str) else v for v in value)
    if isinstance(value, (int, float)):
        return fmt_number(value)
    return str(value)


def quote_for_command(text: str) -> str:
    """Quote a value for F3D's command tokenizer ('#' starts a comment, spaces split)."""
    if text and not any(c in text for c in " \t#'\"\\;"):
        return text
    return "'" + text.replace("\\", "\\\\").replace("'", "\\'") + "'"


def parse_numbers(text: str, n: int | None = None) -> list[float]:
    vals = [float(v) for v in text.replace(";", ",").split(",") if v.strip()]
    if n is not None and len(vals) != n:
        raise ValueError(f"expected {n} numbers, got {len(vals)}")
    return vals


def parse_direction(text: str) -> list[float]:
    t = text.strip().upper().replace(" ", "")
    if t and all(c in "+-XYZ" for c in t):
        vec, sign = [0.0, 0.0, 0.0], 1.0
        for c in t:
            if c in "+-":
                sign = 1.0 if c == "+" else -1.0
            else:
                vec["XYZ".index(c)] = sign
                sign = 1.0
        if any(vec):
            return vec
    return parse_numbers(text, 3)
