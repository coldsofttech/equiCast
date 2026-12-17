"""Build the Windows app: front end, compiled wheels, then a frozen one-folder app.

It builds the front end and compiled (Nuitka) wheels of equicast, equicast-api and equicast-desktop
into ``dist/``, installs them into a fresh environment at ``.freeze/venv`` with PyInstaller, runs
``installer/pyinstaller/equicast.spec`` and writes
``dist/equicast-desktop-<version>-windows-x64.zip``. ``--no-build`` freezes the wheels already in
the folder. ``--setup`` also writes ``dist/equicast-desktop-<version>-windows-x64-setup.exe``
(needs NSIS). With ``SIGN_PFX`` and ``SIGN_PASSWORD`` set, the app and the setup are
Authenticode-signed.

``--only PACKAGE`` builds just that compiled wheel into the folder and stops, so the wheels can be
built in parallel jobs and frozen afterwards with ``--no-build``.

Usage: ``python packages/desktop/scripts/build.py [--no-build] [--only PACKAGE] [--setup]
[--wheels DIR] [--python 3.15]``
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

import _build_paths as paths

if TYPE_CHECKING:
    import argparse
    from pathlib import Path


def _parse(argv: list[str] | None) -> argparse.Namespace:
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Build the desktop app for Windows.")
    parser.add_argument("--no-build", action="store_true", help="freeze the wheels in --wheels")
    parser.add_argument("--only", metavar="PACKAGE", help="only build this compiled wheel")
    parser.add_argument("--setup", action="store_true", help="also build the setup (needs NSIS)")
    parser.add_argument(
        "--wheels", type=Path, default=paths._ROOT / "dist", help="folder for wheels and results"
    )
    parser.add_argument("--python", default="3.15", help="Python version of the app")
    args = parser.parse_args(argv)
    args.wheels = args.wheels.resolve()  # makensis resolves relative paths against the .nsi
    return args


def _freeze(wheels: list[Path], python_version: str) -> Path:
    """Install the wheels into a fresh environment, run PyInstaller and return the app folder."""
    import shutil

    uv = paths._tool("uv")
    name = paths._settings()["freeze"]["name"]
    installer = paths._INSTALLER / "pyinstaller"
    shutil.rmtree(paths._WORK, ignore_errors=True)
    venv = paths._WORK / "venv"
    paths._run(uv, "venv", "--python", python_version, venv)
    python = venv / "Scripts" / "python.exe"
    # Everything comes from the lock file: the app's dependencies and PyInstaller.
    locked = paths._WORK / "requirements.txt"
    paths._run(
        uv, "export", "--frozen", "--package", "equicast-desktop", "--no-default-groups",
        "--group", "installer", "--no-emit-workspace", "--output-file", locked,
    )  # fmt: skip
    paths._run(uv, "pip", "install", "--python", python, "-r", locked)
    paths._run(uv, "pip", "install", "--python", python, "--no-deps", *wheels)
    out = paths._WORK / "dist"
    paths._run(
        python, "-m", "PyInstaller", installer / f"{name}.spec", "--noconfirm",
        "--distpath", out, "--workpath", paths._WORK / "work",
    )  # fmt: skip
    folder = out / name
    paths._run(folder / f"{name}.exe", "--version")  # the frozen interpreter starts and imports
    return folder


def _zip(folder: Path, target: Path) -> None:
    """Zip the app folder, keeping the folder itself as the top level."""
    import zipfile

    target.unlink(missing_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                archive.write(path, f"{folder.name}/{path.relative_to(folder).as_posix()}")


def _main(argv: list[str] | None = None) -> None:
    args = _parse(argv)
    if sys.platform != "win32":
        raise SystemExit("The desktop app is built on Windows only.")

    from _build_setup import _build_setup
    from _build_sign import _sign
    from _build_wheels import _build_wheels, _wheel

    packages = paths._settings()["freeze"]["compiled"]
    if args.only:
        if args.only not in packages:
            raise SystemExit(f"{args.only} is not one of {', '.join(packages)}.")
        _build_wheels(args.wheels, [args.only], args.python)
        return
    if not args.no_build:
        _build_wheels(args.wheels, packages, args.python)
    folder = _freeze([_wheel(args.wheels, package) for package in packages], args.python)
    _sign(folder / f"{folder.name}.exe")  # before the zip and the setup take a copy
    import shutil

    eula = paths._ROOT / paths._settings()["setup"]["eula"]
    shutil.copyfile(eula, folder / "EULA.txt")

    target = args.wheels / f"equicast-desktop-{paths._version()}-windows-x64.zip"
    _zip(folder, target)
    print(f"wrote {target}")
    if args.setup:
        setup = _build_setup(folder, args.wheels)
        _sign(setup)
        print(f"wrote {setup}")


if __name__ == "__main__":
    _main()
