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
        # Drop inherited entries and grant full control to this user's SID alone.
        _run("icacls.exe", str(path), "/inheritance:r", "/grant:r", f"*{_user_sid()}:F")
    else:
        path.chmod(0o600)


@cache
def _user_sid() -> str:
    """Return the current Windows user's SID, which, unlike the name, is never ambiguous."""
    output = _run("whoami.exe", "/user", "/fo", "csv", "/nh")
    return output.strip().rsplit(",", 1)[-1].strip('"')


def _run(program: str, *arguments: str) -> str:
    """Run a Windows system program by its full path, without a console window."""
    import os
    import subprocess

    executable = os.path.join(os.environ.get("SYSTEMROOT", r"C:\Windows"), "System32", program)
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
