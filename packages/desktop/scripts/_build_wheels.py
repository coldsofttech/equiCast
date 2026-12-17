"""Build the front end and the compiled wheels the app is frozen from."""

from __future__ import annotations

from typing import TYPE_CHECKING

import _build_paths as paths

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path


def _wheel(folder: Path, package: str) -> Path:
    """Return the one wheel of ``package`` in ``folder``."""
    found = sorted(folder.glob(f"{package.replace('-', '_')}-*.whl"))
    if len(found) != 1:
        raise SystemExit(f"Expected one {package} wheel in {folder}, found {len(found)}.")
    return found[0]


def _build_wheels(folder: Path, packages: Sequence[str], python: str) -> None:
    """Build the front end if ``packages`` holds the window, then their compiled wheels.

    Needs Node.js for the front end and a C compiler (Nuitka offers to download one).
    """
    import os

    npm = paths._tool("npm")
    uv = paths._tool("uv")
    if "equicast-desktop" in packages:
        paths._run(npm, "ci", "--prefix", paths._UI)
        paths._run(npm, "run", "build", "--prefix", paths._UI)
    env = {**os.environ, "PYD_BUILD": "1"}
    for package in packages:
        for old in folder.glob(f"{package.replace('-', '_')}-*.whl"):
            old.unlink()
        paths._run(
            uv, "build", "--wheel", "--package", package, "--python", python,
            "--out-dir", folder, env=env,
        )  # fmt: skip
