"""Websites of the fund families behind ETFs, which Yahoo Finance gives no website for.

The list shipped in ``fund.toml`` is the base. A caller can add entries with
``set_extra``, and they are tried before the shipped ones.
"""

from __future__ import annotations

import typing as _typing
from _thread import allocate_lock as _allocate_lock
from pathlib import Path as _Path

if _typing.TYPE_CHECKING:
    from collections.abc import Iterable

__all__ = ["fund_family_website", "set_extra"]

_BUNDLED_FILE = _Path(__file__).parent / "data" / "fund.toml"

_lock = _allocate_lock()
_extra: tuple[tuple[str, str], ...] = ()
_merged: tuple[tuple[str, str], ...] | None = None


def set_extra(entries: Iterable[tuple[str, str]]) -> None:
    """Try these ``(keyword, website)`` pairs before the shipped ones, replacing earlier extras."""
    global _extra, _merged
    with _lock:
        _extra = tuple((keyword.lower(), website) for keyword, website in entries)
        _merged = None


def fund_family_website(*names: str) -> str:
    """Return the website of the fund family named in the first name that matches, or ``""``.

    Pass the fund family Yahoo reports first, then the fund's own name as a fallback.
    """
    import re

    families = _families()
    for name in names:
        lowered = name.lower()
        for keyword, website in families:
            if re.search(rf"\b{re.escape(keyword)}", lowered):
                return website
    return ""


def _families() -> tuple[tuple[str, str], ...]:
    import tomllib

    global _merged
    with _lock:
        if _merged is None:
            shipped = tomllib.loads(_BUNDLED_FILE.read_text(encoding="utf-8"))["families"]
            _merged = _extra + tuple((item["keyword"], item["website"]) for item in shipped)
        return _merged
