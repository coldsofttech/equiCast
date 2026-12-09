"""Compile one package with Nuitka and add its type stubs and data files."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from build_support.data import copy_data
from build_support.modules import MODULES

if TYPE_CHECKING:
    from build_support.modules import Module

_OUT = Path("build/nuitka")
_STUBS = Path("build/stubs")


def compile_module(module: Module, target: Path) -> None:
    """Build ``module`` into the extension module ``target``, with stubs and data beside it."""
    import shutil
    import subprocess
    import sys

    name = module.name
    shutil.rmtree(_OUT, ignore_errors=True)
    shutil.rmtree(_STUBS, ignore_errors=True)
    # The bundled packages are separate extension modules, so none follows an import into another.
    others = [f"--nofollow-import-to={other.name}" for other in MODULES if other is not module]
    subprocess.run(  # noqa: S603
        [
            sys.executable,
            "-m",
            "nuitka",
            "--module",
            str(module.source),
            f"--include-package={name}",
            *others,
            f"--output-dir={_OUT}",
            "--assume-yes-for-downloads",
            "--remove-output",
        ],
        check=True,
    )
    binary = next(p for p in _OUT.glob(f"{name}.*") if p.suffix in {".pyd", ".so"})
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(binary, target)

    from mypy.stubgen import main as stubgen

    stubgen(["-o", str(_STUBS), str(module.source)])
    folder = target.parent / name
    shutil.copytree(_STUBS / name, folder, dirs_exist_ok=True)
    (folder / "py.typed").touch()
    copy_data(module, folder)
