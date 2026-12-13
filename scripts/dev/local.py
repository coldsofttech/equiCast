"""Install the Pro bundle from local checkouts into this repository's ``.venv``, for testing.

    python scripts/dev/local.py             # build the wheels and install the Pro bundle
    python scripts/dev/local.py --remove    # back to the free version

It expects ``equiCast-Premium`` and ``equiCast-Entitlements`` next to this repository, or their
locations in ``EQUICAST_PREMIUM_PATH`` and ``EQUICAST_ENTITLEMENTS_PATH``. Building needs a C
compiler, Node for the add-on screens, and access to the private repositories they depend on.
``uv sync`` removes what this installs, so run it again afterwards.
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

_BUNDLE = "equicast-bundle-pro"
_ADDONS = (
    "equicast-addon-benchmark",
    "equicast-addon-diversification",
    "equicast-addon-heatmap",
    "equicast-addon-risk",
    "equicast-addon-watchlists",
)
_RUNTIME = "equicast-entitlements"


def _root() -> Path:
    from pathlib import Path

    return Path(__file__).resolve().parents[2]


def _checkout(name: str, variable: str) -> Path:
    """Return the local checkout of ``name``, or stop with how to point at it."""
    import os
    from pathlib import Path

    path = Path(os.environ.get(variable) or _root().parent / name).resolve()
    if not path.is_dir():
        raise SystemExit(f"{name} was not found at {path}. Set {variable} to its location.")
    return path


def _uv(*args: str | Path, cwd: Path) -> None:
    import shutil
    import subprocess

    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("uv is not installed or not on PATH.")
    command = [uv, *(str(arg) for arg in args)]
    print(f"> uv {' '.join(command[1:])}", flush=True)  # noqa: T201 - show each command
    code = subprocess.run(command, cwd=cwd, check=False).returncode  # noqa: S603
    if code:
        raise SystemExit(code)


def _build_screens(premium: Path) -> None:
    """Build the ``ui/`` folder of each add-on that has one, so its wheel carries the screen."""
    import shutil
    import subprocess

    for package in sorted(premium.glob("packages/add-ons/*/*/ui/package.json")):
        npm = shutil.which("npm")
        if npm is None:
            raise SystemExit("npm is not installed or not on PATH; the add-on screens need Node.")
        for args in (("ci", "--no-audit", "--no-fund"), ("run", "build")):
            print(f"> npm {' '.join(args)}  ({package.parent.parent.name})", flush=True)  # noqa: T201
            code = subprocess.run([npm, *args], cwd=package.parent, check=False).returncode  # noqa: S603
            if code:
                raise SystemExit(code)


def _build(wheels: Path) -> None:
    """Build the licensing runtime, the add-ons and the bundle into ``wheels``."""
    premium = _checkout("equiCast-Premium", "EQUICAST_PREMIUM_PATH")
    entitlements = _checkout("equiCast-Entitlements", "EQUICAST_ENTITLEMENTS_PATH")
    wheels.mkdir(parents=True, exist_ok=True)
    # Old wheels of these packages would otherwise compete with the new ones.
    for name in (_BUNDLE, *_ADDONS, _RUNTIME):
        for old in wheels.glob(f"{name.replace('-', '_')}-*.whl"):
            old.unlink()
    _uv("build", "--wheel", entitlements / "runtime", "--out-dir", wheels, cwd=entitlements)
    _build_screens(premium)
    _build_premium(premium, wheels)


def _build_premium(premium: Path, wheels: Path) -> None:
    """Build every Premium add-on and bundle into its ``dist``, then copy the ones needed."""
    import shutil

    patterns = [f"{name.replace('-', '_')}-*.whl" for name in (*_ADDONS, _BUNDLE)]
    dist = premium / "dist"
    for pattern in patterns:
        for old in dist.glob(pattern):
            old.unlink()
    _uv("run", "bundlery", "build", "--no-isolation", cwd=premium)
    for pattern in patterns:
        built = list(dist.glob(pattern))
        if not built:
            raise SystemExit(f"The build made no {pattern} in {dist}.")
        shutil.copy2(built[0], wheels)


def _install(wheels: Path) -> None:
    fresh = [arg for name in (_BUNDLE, *_ADDONS, _RUNTIME) for arg in ("--reinstall-package", name)]
    _uv("pip", "install", "--find-links", wheels, *fresh, _BUNDLE, cwd=_root())


def main(argv: Sequence[str] | None = None) -> int:
    """Run the script and return the exit code."""
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Install the Pro bundle from local checkouts.")
    parser.add_argument(
        "--wheels",
        type=Path,
        default=_root().parent / "wheels",
        help="folder to build the wheels into (default: beside this repository)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--build-only", action="store_true", help="build the wheels, install nothing")
    mode.add_argument("--remove", action="store_true", help="uninstall the Pro packages")
    args = parser.parse_args(argv)

    if args.remove:
        _uv("pip", "uninstall", _BUNDLE, *_ADDONS, _RUNTIME, cwd=_root())
        return 0
    wheels = args.wheels.resolve()
    _build(wheels)
    if not args.build_only:
        _install(wheels)
    return 0


if __name__ == "__main__":
    sys.exit(main())
