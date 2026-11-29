"""Websites of the providers behind market indexes, which Yahoo Finance gives no website for.

The list shipped in ``index.toml`` is the base. A caller can add entries with
``set_extra``, and they are tried before the shipped ones.
"""

import re
import threading
import tomllib
from collections.abc import Iterable
from pathlib import Path
from typing import Any

BUNDLED_FILE = Path(__file__).with_name("index.toml")
_INDEX = "INDEX"

_lock = threading.Lock()
_extra: tuple[tuple[str, str], ...] = ()
_merged: tuple[tuple[str, str], ...] | None = None


def set_extra(entries: Iterable[tuple[str, str]]) -> None:
    """Try these ``(keyword, website)`` pairs before the shipped ones, replacing earlier extras."""
    global _extra, _merged
    with _lock:
        _extra = tuple((keyword.lower(), website) for keyword, website in entries)
        _merged = None


def index_provider_website(info: dict[str, Any]) -> str:
    """Return the website of the provider named in an index's name, or ``""``.

    Only an index (Yahoo's ``quoteType``) is looked up; anything else gives ``""``.
    """
    if str(info.get("quoteType") or "").upper() != _INDEX:
        return ""
    providers = _providers()
    for name in (info.get("longName"), info.get("shortName")):
        lowered = str(name or "").lower()
        for keyword, website in providers:
            if re.search(rf"\b{re.escape(keyword)}", lowered):
                return website
    return ""


def _providers() -> tuple[tuple[str, str], ...]:
    global _merged
    with _lock:
        if _merged is None:
            shipped = tomllib.loads(BUNDLED_FILE.read_text(encoding="utf-8"))["provider"]
            _merged = _extra + tuple((item["keyword"], item["website"]) for item in shipped)
        return _merged
