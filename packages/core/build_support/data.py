"""The files a compiled package still reads from disk: settings, templates and migrations."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

    from build_support.modules import Module

_PATTERNS = ("*.toml", "*.mako", "*.json", "*.tmpl")


def copy_data(module: Module, folder: Path) -> None:
    """Copy the package's data files into ``folder``, which holds its type stubs.

    Alembic only runs migrations from real files, so those ship as source.
    """
    import shutil

    source = module.source
    files = [path for pattern in _PATTERNS for path in source.rglob(pattern)]
    migrations = source / "_db" / "_migrations"
    if migrations.is_dir():
        files += [migrations / "env.py", *migrations.glob("versions/[0-9]*.py")]
    for data in files:
        copy = folder / data.relative_to(source)
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(data, copy)
