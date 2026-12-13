"""Wrap the frozen app folder in an NSIS setup."""

from __future__ import annotations

from typing import TYPE_CHECKING

import _build_paths as paths

if TYPE_CHECKING:
    from pathlib import Path


def _nsis_text(value: str) -> str:
    return value.replace("$", "$$").replace('"', '$\\"')


def _numeric_version(text: str) -> str:
    import re

    numbers = re.findall(r"\d+", text)[:4]
    return ".".join(numbers + ["0"] * (4 - len(numbers)))


def _write_files(folder: Path, target: Path) -> Path:
    """Write the uninstall macro: the files setup installs, so only those are removed."""
    lines = ["; Written by build.py: what setup puts in the install folder.", "!macro Remove_files"]
    found = sorted(folder.rglob("*"))
    for path in found:
        if path.is_file():
            lines.append(f'  Delete "$INSTDIR\\{_nsis_text(str(path.relative_to(folder)))}"')
    for path in sorted((p for p in found if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        lines.append(f'  RMDir "$INSTDIR\\{_nsis_text(str(path.relative_to(folder)))}"')
    lines.append("!macroend")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def _find_makensis() -> str:
    import os
    import shutil
    from pathlib import Path

    found = shutil.which("makensis")
    if found:
        return found
    for variable in ("ProgramFiles(x86)", "ProgramFiles"):
        candidate = Path(os.environ.get(variable, "")) / "NSIS" / "makensis.exe"
        if candidate.is_file():
            return str(candidate)
    raise SystemExit("makensis not found. Install NSIS (see installer/tools.toml).")


def _build_setup(folder: Path, out: Path) -> Path:
    """Build the setup from the frozen app ``folder`` into ``out`` and return it."""
    config = paths._settings()
    setup, freeze = config["setup"], config["freeze"]
    version = paths._version()
    target = out / f"equicast-desktop-{version}-windows-x64-setup.exe"
    target.unlink(missing_ok=True)
    flags = {
        "GUID": setup["guid"],
        "APP_NAME": setup["title"],
        "APP_VERSION": version,
        "APP_VERSION_NUMERIC": _numeric_version(version),
        "STAGE_DIR": folder,
        "FILES_FILE": _write_files(folder, paths._WORK / "files.nsh"),
        "UI_EXE": f"{freeze['name']}.exe",
        "OUT_FILE": target,
        "ICON_FILE": paths._ROOT / setup["icon"],
        "HEADER_IMAGE": paths._ROOT / setup["header-image"],
        "WELCOME_IMAGE": paths._ROOT / setup["welcome-image"],
        "LICENSE_FILE": paths._ROOT / setup["licence"],
        "AGREEMENT_FILE": paths._ROOT / setup["eula"],
        "PUBLISHER": freeze["publisher"],
        "INSTALL_DIR": setup["install-dir"].replace("/", "\\"),
        "INSTALL_DIR_DEPTH": len(setup["install-dir"].split("/")),
        "START_MENU_DIR": setup["start-menu-dir"].replace("/", "\\"),
        "START_MENU_DIR_DEPTH": len(setup["start-menu-dir"].split("/")),
        "URL": setup["homepage"],
        "SUPPORT_URL": setup["issues"],
        "UPDATE_URL": setup["changelog"],
    }
    paths._run(
        _find_makensis(), "/V2", *(f"/D{key}={value}" for key, value in flags.items()),
        paths._ROOT / setup["nsi"],
    )  # fmt: skip
    return target
