"""Restrict a file to its owner: mode ``600``, or an access list of one user on Windows."""

from __future__ import annotations

import sys
from functools import cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


def _restrict(path: Path) -> None:
    """Allow only the current user to read or change ``path``."""
    if sys.platform == "win32":
        # /inheritance:r leaves entries set on the file itself, so first reset them all to
        # inherited ones, then drop those and grant full control to this user's SID alone.
        _run("icacls.exe", str(path), "/reset")
        _run("icacls.exe", str(path), "/inheritance:r", "/grant:r", f"*{_user_sid()}:F")
    else:
        path.chmod(0o600)


@cache
def _user_sid() -> str:
    """Return the current Windows user's SID, which, unlike the name, is never ambiguous."""
    output = _run("whoami.exe", "/user", "/fo", "csv", "/nh")
    return output.strip().rsplit(",", 1)[-1].strip('"')


def _system_directory() -> str:
    """Return System32, as told by Windows so no environment variable can redirect it."""
    if sys.platform != "win32":
        raise OSError("There is no Windows system directory on this platform")
    import ctypes

    buffer = ctypes.create_unicode_buffer(260)
    if not ctypes.windll.kernel32.GetSystemDirectoryW(buffer, len(buffer)):
        raise ctypes.WinError()
    return buffer.value


def _run(program: str, *arguments: str) -> str:
    """Run a Windows system program by its full path, without a console window."""
    import os
    import subprocess

    executable = os.path.join(_system_directory(), program)
    try:
        result = subprocess.run(  # noqa: S603 - a system program, no shell
            [executable, *arguments],
            capture_output=True,
            check=True,
            text=True,
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.CalledProcessError as error:
        raise OSError(f"{program} failed with exit code {error.returncode}") from error
    return result.stdout
