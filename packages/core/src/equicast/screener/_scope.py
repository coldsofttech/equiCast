"""The scope a user gets before they choose one, and the country the computer is set to."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Collection, Sequence

    from equicast.screener._models import Scope


def _locale_region() -> str | None:
    """Return the country code of the computer's locale, in lower case, or ``None`` if unknown."""
    import locale
    import os
    import re
    import sys

    candidates: list[str] = []
    if sys.platform == "win32":
        import ctypes

        buffer = ctypes.create_unicode_buffer(85)
        if ctypes.windll.kernel32.GetUserDefaultLocaleName(buffer, len(buffer)):  # type: ignore[attr-defined,unused-ignore]
            candidates.append(buffer.value)
    candidates.extend(
        value for value in (os.environ.get("LC_ALL"), os.environ.get("LANG")) if value
    )
    candidates.append(locale.getlocale()[0] or "")
    for candidate in candidates:
        found = re.match(r"^[A-Za-z]{2,3}[_-]([A-Za-z]{2})(?![A-Za-z])", candidate)
        if found:
            return found.group(1).lower()
    return None


def default_scope(known_regions: Collection[str] = ()) -> Scope:
    """Return the scope of a user who has not chosen one.

    It is the largest securities of the user's country, from the computer's locale; the country
    is the fallback region when the locale is unknown or the Screener has no securities there.
    The rules are matched with OR, so the scope covers every kind of security in that country.
    """
    from equicast.screener._models import Scope, ScopeRule
    from equicast.screener._sync._settings import DEFAULT_SCOPE_LIMIT, FALLBACK_REGION

    region = _locale_region()
    if region is None or (known_regions and region not in known_regions):
        region = FALLBACK_REGION
    return Scope(rules=(ScopeRule("region", (region,)),), limit=DEFAULT_SCOPE_LIMIT)


def with_tickers(scope: Scope, symbols: Sequence[str]) -> Scope:
    """Return the scope with these symbols in it too, whatever their region or size.

    A scope that already covers everything, or no symbols, is returned unchanged.
    """
    from dataclasses import replace

    from equicast.screener._models import ScopeRule

    if scope.everything or not symbols:
        return scope
    return replace(scope, rules=(*scope.rules, ScopeRule("tickers", tuple(symbols))))
