"""Find the modules PyInstaller cannot see inside the compiled (binary) distributions."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable
    from importlib.metadata import Distribution
    from pathlib import Path


def _stdlib_modules(folders: Iterable[Path]) -> list[str]:
    """Return the standard library modules the ``.py`` files under ``folders`` import.

    Imports inside functions count too. ``node_modules`` is skipped.
    """
    import ast

    found: set[str] = set()
    for folder in folders:
        for path in folder.rglob("*.py"):
            if "node_modules" in path.parts:
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    names = [node.module, *(f"{node.module}.{a.name}" for a in node.names)]
                else:
                    continue
                found.update(n for n in names if n.split(".")[0] in sys.stdlib_module_names)
    return sorted(found)


def _top_levels(distribution: Distribution) -> set[str]:
    """Return the names a distribution is imported as."""
    listed = distribution.read_text("top_level.txt")
    if listed:
        return {line.strip().replace("/", ".") for line in listed.splitlines() if line.strip()}
    found = set()
    for file in distribution.files or []:
        part = file.parts[0]
        if part.startswith(("..", "__")) or part.endswith((".dist-info", ".data", ".pth")):
            continue
        name = part.split(".")[0] if part.endswith((".py", ".pyd")) else part
        if name.isidentifier():
            found.add(name)
    return found


def _third_party_modules(compiled: Iterable[str]) -> list[str]:
    """Return the libraries the compiled distributions need, and what those need in turn."""
    from importlib import metadata

    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name

    names = list(compiled)
    own = {canonicalize_name(name) for name in names}
    pending = [Requirement(text) for name in names for text in metadata.requires(name) or []]
    seen: set[tuple[str, frozenset[str]]] = set()
    modules: set[str] = set()
    while pending:
        requirement = pending.pop()
        name = canonicalize_name(requirement.name)
        extras = frozenset(requirement.extras)
        if name in own or (name, extras) in seen:
            continue
        # The requirements of our own packages carry markers such as sys_platform.
        if requirement.marker and not requirement.marker.evaluate({"extra": ""}):
            continue
        seen.add((name, extras))
        try:
            distribution = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        modules |= _top_levels(distribution)
        for text in distribution.requires or []:
            needed = Requirement(text)
            if needed.marker is None or any(
                needed.marker.evaluate({"extra": extra}) for extra in ("", *extras)
            ):
                pending.append(Requirement(str(needed).split(";")[0]))
    return sorted(modules)
