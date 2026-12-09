"""Lets a package load each public name from its own module the first time it is used."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping


def lazy(
    package: str, exports: Mapping[str, str | tuple[str, str]], names: list[str]
) -> tuple[Callable[[str], Any], Callable[[], list[str]]]:
    """Return a module ``__getattr__`` and ``__dir__`` for ``package``.

    ``exports`` maps a public name to the module that defines it, or to ``(module, name)`` when
    it is defined under another name there.
    """

    def getattr_(name: str) -> Any:
        target = exports.get(name)
        if target is None:
            raise AttributeError(f"module {package!r} has no attribute {name!r}")
        from importlib import import_module

        module, attribute = (target, name) if isinstance(target, str) else target
        value = getattr(import_module(module), attribute)
        sys.modules[package].__dict__[name] = value
        return value

    def dir_() -> list[str]:
        return sorted(names)

    return getattr_, dir_
