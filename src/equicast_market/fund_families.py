"""Websites of the fund families behind ETFs, which Yahoo Finance gives no website for.

The list shipped in ``fund_families.toml`` is the base. A caller can add entries with
``set_extra``, and they are tried before the shipped ones.
"""

import re
import threading
import tomllib
from collections.abc import Iterable
from pathlib import Path

BUNDLED_FILE = Path(__file__).with_name("fund_families.toml")

_lock = threading.Lock()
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
    families = _families()
    for name in names:
        lowered = name.lower()
        for keyword, website in families:
            if re.search(rf"\b{re.escape(keyword)}", lowered):
                return website
    return ""


def _families() -> tuple[tuple[str, str], ...]:
    global _merged
    with _lock:
        if _merged is None:
            shipped = tomllib.loads(BUNDLED_FILE.read_text(encoding="utf-8"))["family"]
            _merged = _extra + tuple((item["keyword"], item["website"]) for item in shipped)
        return _merged
