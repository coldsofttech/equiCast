"""Where the build reads from and writes to, and how it runs commands."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

_DESKTOP = Path(__file__).resolve().parents[1]
_ROOT = _DESKTOP.parents[1]
_INSTALLER = _DESKTOP / "installer"
_UI = _DESKTOP / "src" / "equicast_desktop" / "ui"
_INIT = _DESKTOP / "src" / "equicast_desktop" / "__init__.py"
_WORK = _ROOT / ".freeze"


def _run(*command: str | Path, env: dict[str, str] | None = None) -> None:
    """Run a command from the repository root, stopping the build if it fails."""
    import subprocess

    subprocess.run([str(part) for part in command], check=True, cwd=_ROOT, env=env)  # noqa: S603


def _tool(name: str) -> str:
    """Return the path of a program that must be on PATH."""
    import shutil

    found = shutil.which(name)
    if found is None:
        raise SystemExit(f"{name} must be on PATH.")
    return found


def _version() -> str:
    """Return the desktop package's ``__version__``, which names the artefacts."""
    import re

    match = re.search(r'^__version__ = "([^"]+)"', _INIT.read_text(encoding="utf-8"), re.MULTILINE)
    if match is None:
        raise SystemExit(f"No __version__ in {_INIT}.")
    return match.group(1)


def _settings() -> dict[str, Any]:
    """Return the tables of ``installer/build.toml``."""
    import tomllib

    return tomllib.loads((_INSTALLER / "build.toml").read_text(encoding="utf-8"))
