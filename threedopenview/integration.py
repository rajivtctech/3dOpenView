# SPDX-License-Identifier: GPL-3.0-or-later
"""Make 3dOpenView the viewer for 3D files (SPEC F-12), for the current user only.

Linux: a desktop entry listing the file types, MIME definitions for formats the system does
not know yet, and `xdg-mime default`. Formats the system already knows under a 3D type are
associated as they are; an extension the system uses for something else (Nintendo 3DS ROMs
are *.3ds, ABC music is *.abc) is left alone unless chosen explicitly.

Windows: per-user registration (HKCU, no administrator rights) as a ProgID, an "Open with"
candidate for each extension and a registered application with capabilities. Windows 10/11
do not let a program make itself the default silently, so --set-default then opens
Settings › Default apps at 3dOpenView, where the user confirms.

Everything here is free of Qt and is also run by `3dopenview --register-viewer`.
"""
from __future__ import annotations

import ntpath
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

APP_ID = "3dopenview"                 # desktop file / icon name
PROGID = "3dOpenView.Model"
APP_NAME = "3dOpenView"
VENDOR_KEY = r"Software\T&C Technology\3dOpenView"
CAPABILITIES = VENDOR_KEY + r"\Capabilities"
ICONS = Path(__file__).resolve().parent / "data" / "icons"

# Not ours to take: picture formats, and extensions too generic to claim.
IMAGE_EXT = {"png", "jpg", "jpeg", "bmp", "tga", "tif", "tiff", "hdr", "pic", "webp", "exr"}
GENERIC_EXT = {"bin", "e", "g", "x", "nc", "cdf", "ncdf", "gml", "210", "p21", "stpnc", "csd",
               "qi", "sbet", "dcm", "pts"}
# Extensions whose system type is something else, but taken by default: shared-mime-info
# calls *.obj an old TGIF drawing, while Wavefront OBJ files are everywhere.
OVERRIDE_DEFAULT = {"obj"}


@dataclass(frozen=True)
class FileType:
    ext: str            # without the dot, lower case
    mime: str           # F3D's MIME type for it
    description: str
    reader: str


def file_types() -> list[FileType]:
    """The 3D formats this build of F3D can open (from its readers), one per extension."""
    import f3d
    out: dict[str, FileType] = {}
    for r in f3d.Engine.get_readers_info():
        mime = (list(r.mime_types) or [f"application/x-extension-{r.name.lower()}"])[0]
        for e in r.extensions:
            e = e.lower().lstrip(".")
            if e in IMAGE_EXT or e in GENERIC_EXT or e in out:
                continue
            out[e] = FileType(e, mime, r.description, r.name)
    return sorted(out.values(), key=lambda t: t.ext)


def launch_command() -> list[str]:
    """How to start this program: the frozen executable, the installed launcher, or Python."""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    exe = shutil.which(APP_ID)
    if exe:
        return [exe]
    py = sys.executable
    if os.name == "nt":
        w = Path(py).with_name("pythonw.exe")
        py = str(w) if w.exists() else py
    return [py, "-m", "threedopenview"]


# --- Linux ------------------------------------------------------------------------------------
def _data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")


def _data_dirs() -> list[Path]:
    dirs = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    return [Path(d) for d in dirs.split(":") if d]


def system_globs(dirs: list[Path] | None = None) -> dict[str, list[str]]:
    """extension -> MIME types the desktop already assigns at the highest weight (from
    shared-mime-info globs2; e.g. *.stl is both model/stl and its old alias
    application/sla), ignoring our own package so a re-run sees the system's view."""
    found: dict[str, tuple[int, list[str]]] = {}
    for d in (dirs if dirs is not None else [*reversed(_data_dirs()), _data_home()]):
        g = d / "mime" / "globs2"
        if not g.exists():
            continue
        for ln in g.read_text(errors="replace").splitlines():
            parts = ln.split(":")
            if len(parts) < 3 or ln.startswith("#"):
                continue
            weight, mime, glob = int(parts[0]), parts[1], parts[2]
            if not glob.startswith("*.") or any(c in glob[2:] for c in "*?["):
                continue
            ext = glob[2:].lower()
            if mime.startswith(f"application/x-{APP_ID}-"):
                continue
            w, mimes = found.get(ext, (-1, []))
            if weight > w:
                found[ext] = (weight, [mime])
            elif weight == w and mime not in mimes:
                mimes.append(mime)
    return {e: m for e, (_, m) in found.items()}


def _as_list(v) -> list[str]:
    return [v] if isinstance(v, str) else list(v or [])


def classify(types: list[FileType], globs: dict) -> dict[str, str]:
    """ext -> 'known' (system has a 3D type), 'new' (system has none) or 'conflict'."""
    out = {}
    for t in types:
        ms = _as_list(globs.get(t.ext))
        out[t.ext] = "new" if not ms else "known" if any(
            m.startswith("model/") or m == t.mime for m in ms) else "conflict"
    return out


def default_choice(types: list[FileType], globs: dict | None = None) -> set[str]:
    """Extensions to take unless the user says otherwise: all but conflicts (bar .obj)."""
    kinds = classify(types, system_globs() if globs is None else globs)
    return {e for e, k in kinds.items() if k != "conflict" or e in OVERRIDE_DEFAULT}


def linux_plan(types: list[FileType], chosen: set[str], globs: dict):
    """(MIME types to associate, MIME definitions to add as (mime, ext, description,
    weight))."""
    kinds = classify(types, globs)
    taken = {m for v in globs.values() for m in _as_list(v)}
    assoc, define = [], []
    for t in types:
        if t.ext not in chosen:
            continue
        if kinds[t.ext] == "known":
            assoc += _as_list(globs[t.ext])        # every name the system may detect
        else:
            # our own type name, so a system type of the same name is never redefined
            mime = t.mime if kinds[t.ext] == "new" and t.mime not in taken \
                else f"application/x-{APP_ID}-{t.ext}"
            weight = 60 if kinds[t.ext] == "conflict" else 50   # 60 beats the default 50
            define.append((mime, t.ext, t.description, weight))
            assoc.append(mime)
    return sorted(set(assoc)), define


def mime_package_xml(define) -> str:
    by_mime: dict[str, list] = {}
    for mime, ext, desc, weight in define:
        by_mime.setdefault(mime, []).append((ext, desc, weight))
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">',
             "  <!-- 3D formats added by 3dOpenView (SPEC F-12) -->"]
    for mime, rows in sorted(by_mime.items()):
        parts.append(f'  <mime-type type="{escape(mime)}">')
        parts.append(f"    <comment>{escape(rows[0][1])} 3D model</comment>")
        parts.append(f'    <generic-icon name="{APP_ID}"/>')
        for ext, _desc, weight in rows:
            parts.append(f'    <glob pattern="*.{escape(ext)}" weight="{weight}"/>')
        parts.append("  </mime-type>")
    parts.append("</mime-info>")
    return "\n".join(parts) + "\n"


def _desktop_quote(arg: str) -> str:
    if not any(c in arg for c in ' \t"\'\\$`'):
        return arg
    return '"' + arg.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$") \
        .replace("`", "\\`") + '"'


def desktop_entry(cmd: list[str], mimes: list[str]) -> str:
    return "\n".join([
        "[Desktop Entry]",
        "Type=Application",
        f"Name={APP_NAME}",
        "GenericName=3D Model Viewer",
        "Comment=View 3D models (CAD, 3D printing, scans, scientific data) with F3D",
        "Exec=" + " ".join(_desktop_quote(a) for a in cmd) + " %F",
        f"Icon={APP_ID}",
        "Terminal=false",
        "Categories=Graphics;3DGraphics;Viewer;",
        "Keywords=3D;model;viewer;STL;STEP;OBJ;glTF;PLY;F3D;",
        "MimeType=" + "".join(m + ";" for m in mimes),
        f"StartupWMClass={APP_ID}",
        ""])


def _run(cmd, report):
    if shutil.which(cmd[0]) is None:
        report.append(f"note: {cmd[0]} not found; skipped")
        return False
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        report.append(f"note: {' '.join(cmd[:2])} … failed: {r.stderr.strip()[:200]}")
    return r.returncode == 0


def register_linux(chosen: set[str] | None = None, set_default: bool = False,
                   cmd: list[str] | None = None) -> list[str]:
    types = file_types()
    globs = system_globs()
    chosen = default_choice(types, globs) if chosen is None else chosen
    assoc, define = linux_plan(types, chosen, globs)
    home = _data_home()
    apps, mime_pkgs = home / "applications", home / "mime" / "packages"
    report = []
    for d in (apps, mime_pkgs):
        d.mkdir(parents=True, exist_ok=True)
    for n in (16, 24, 32, 48, 64, 128, 256):
        dst = home / "icons" / "hicolor" / f"{n}x{n}" / "apps" / f"{APP_ID}.png"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ICONS / f"{APP_ID}-{n}.png", dst)
    (mime_pkgs / f"{APP_ID}.xml").write_text(mime_package_xml(define), encoding="utf-8")
    desktop = apps / f"{APP_ID}.desktop"
    desktop.write_text(desktop_entry(cmd or launch_command(), assoc), encoding="utf-8")
    report.append(f"desktop entry: {desktop}")
    report.append(f"{len(assoc)} file types ({len(define)} newly defined)")
    _run(["update-mime-database", str(home / "mime")], report)
    _run(["update-desktop-database", str(apps)], report)
    _run(["gtk-update-icon-cache", "-q", "-t", str(home / "icons" / "hicolor")], report)
    if set_default:
        if _run(["xdg-mime", "default", f"{APP_ID}.desktop", *assoc], report):
            report.append("3dOpenView is now the default viewer for these types")
    return report


def unregister_linux() -> list[str]:
    home = _data_home()
    report = []
    for p in [home / "applications" / f"{APP_ID}.desktop",
              home / "mime" / "packages" / f"{APP_ID}.xml",
              *(home / "icons" / "hicolor").glob(f"*/apps/{APP_ID}.png")]:
        if p.exists():
            p.unlink()
            report.append(f"removed {p}")
    # defaults that pointed at us fall back to the next handler; drop our lines
    cfg = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "mimeapps.list"
    if cfg.exists():
        lines = cfg.read_text(encoding="utf-8").splitlines()
        kept = [ln for ln in lines if not ln.endswith(f"={APP_ID}.desktop")]
        kept = [ln.replace(f"{APP_ID}.desktop;", "") for ln in kept]
        if kept != lines:
            cfg.write_text("\n".join(kept) + "\n", encoding="utf-8")
            report.append(f"removed 3dOpenView defaults from {cfg}")
    _run(["update-mime-database", str(home / "mime")], report)
    _run(["update-desktop-database", str(home / "applications")], report)
    return report


def current_defaults(mimes: list[str]) -> dict[str, str]:
    """mime -> desktop file currently set as default (Linux, via xdg-mime)."""
    out = {}
    if shutil.which("xdg-mime") is None:
        return out
    for m in mimes:
        r = subprocess.run(["xdg-mime", "query", "default", m], capture_output=True, text=True)
        out[m] = r.stdout.strip()
    return out


# --- Windows ----------------------------------------------------------------------------------
def windows_plan(cmd: list[str], exts: list[str]) -> list[tuple[str, str, str]]:
    """(key under HKEY_CURRENT_USER, value name ('' = default), data) to write."""
    exe = cmd[0]
    command = subprocess.list2cmdline(cmd) + ' "%1"'
    cls = r"Software\Classes"
    plan = [(fr"{cls}\{PROGID}", "", "3D model"),
            (fr"{cls}\{PROGID}", "FriendlyTypeName", "3D model (3dOpenView)"),
            (fr"{cls}\{PROGID}\DefaultIcon", "", f'"{exe}",0'),
            (fr"{cls}\{PROGID}\shell\open", "FriendlyAppName", APP_NAME),
            (fr"{cls}\{PROGID}\shell\open\command", "", command),
            (CAPABILITIES, "ApplicationName", APP_NAME),
            (CAPABILITIES, "ApplicationDescription", "Viewer for 3D models, built on F3D"),
            (CAPABILITIES, "ApplicationIcon", f'"{exe}",0'),
            (r"Software\RegisteredApplications", APP_NAME, CAPABILITIES)]
    name = ntpath.basename(exe)                  # registry paths are Windows paths
    app_key = fr"{cls}\Applications\{name}" if ntpath.splitext(name)[0].lower() == APP_ID \
        else None
    if app_key:
        plan += [(app_key, "FriendlyAppName", APP_NAME),
                 (fr"{app_key}\shell\open\command", "", command)]
    for e in exts:
        plan.append((fr"{cls}\.{e}\OpenWithProgids", PROGID, ""))
        plan.append((fr"{CAPABILITIES}\FileAssociations", f".{e}", PROGID))
        if app_key:
            plan.append((fr"{app_key}\SupportedTypes", f".{e}", ""))
    return plan


def windows_removal(exts: list[str], exe_name: str = f"{APP_ID}.exe"):
    """(trees to delete, (key, value) pairs to delete) under HKEY_CURRENT_USER."""
    cls = r"Software\Classes"
    # only the Capabilities subkey: VENDOR_KEY itself also holds the program's own
    # preferences (Qt's QSettings on Windows), which removing file associations must keep
    trees = [fr"{cls}\{PROGID}", fr"{cls}\Applications\{exe_name}", CAPABILITIES]
    values = [(r"Software\RegisteredApplications", APP_NAME)]
    values += [(fr"{cls}\.{e}\OpenWithProgids", PROGID) for e in exts]
    return trees, values


def _notify_shell():
    import ctypes
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)  # SHCNE_ASSOCCHANGED


def register_windows(chosen: set[str] | None = None, set_default: bool = False,
                     cmd: list[str] | None = None) -> list[str]:
    import winreg
    types = file_types()
    exts = sorted(chosen if chosen is not None else {t.ext for t in types})
    for key, name, data in windows_plan(cmd or launch_command(), exts):
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, data)
    _notify_shell()
    report = [f"registered for {len(exts)} file types (per user)"]
    if set_default:
        open_windows_default_apps()
        report.append("Settings › Default apps opened: choose 3dOpenView there to confirm")
    return report


def open_windows_default_apps():
    # Windows 11 jumps straight to our page; older builds show the Default apps list.
    os.startfile(f"ms-settings:defaultapps?registeredAppUser={APP_NAME}")  # noqa: S606


def _delete_tree(winreg, root, key):
    try:
        with winreg.OpenKey(root, key, 0, winreg.KEY_ALL_ACCESS) as k:
            while True:
                try:
                    sub = winreg.EnumKey(k, 0)
                except OSError:
                    break
                _delete_tree(winreg, root, fr"{key}\{sub}")
        winreg.DeleteKey(root, key)
    except FileNotFoundError:
        pass


def unregister_windows() -> list[str]:
    import winreg
    trees, values = windows_removal([t.ext for t in file_types()],
                                    ntpath.basename(launch_command()[0]))
    for key in trees:
        _delete_tree(winreg, winreg.HKEY_CURRENT_USER, key)
    for key, name in values:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, name)
        except FileNotFoundError:
            pass
    _notify_shell()
    return ["3dOpenView file registrations removed (per user)"]


# --- either -----------------------------------------------------------------------------------
def register(chosen=None, set_default=False) -> list[str]:
    if os.name == "nt":
        return register_windows(chosen, set_default)
    return register_linux(chosen, set_default)


def unregister() -> list[str]:
    return unregister_windows() if os.name == "nt" else unregister_linux()


def cli(register_: bool, set_default: bool) -> int:
    try:
        lines = register(set_default=set_default) if register_ else unregister()
    except Exception as exc:  # noqa: BLE001 — print, don't trace, for installers
        print(f"3dopenview: {exc}", file=sys.stderr)
        return 1
    for ln in lines:
        print(ln)
    return 0
