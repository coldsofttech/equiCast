"""The shipped list of securities, plus any a caller adds.

The shipped list has one folder per region and one TOML file per kind. Each file, such as
``us/etfs.toml``, holds a ``region``, a ``type`` and the ``symbols`` of its listings, one per line
so a change to the list is easy to review. A file that spans several countries instead has a
``[[group]]`` per country, with its own ``region`` and ``symbols``. A listing's name, exchange and
currency are not kept here: they come from the market data vendor, so a ticker that moves to
another exchange is never described wrongly. Entries a caller adds with ``set_extra_listings``
replace shipped ones with the same symbol, and may carry a name, exchange and currency of their own.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import threading
    from collections.abc import Iterable
    from typing import Any

    from equicast.screener._models import Listing

_BUNDLED_DIRECTORY = Path(__file__).parent
INSTRUMENT_TYPES: tuple[str, ...] = (
    "EQUITY",
    "ETF",
    "MUTUALFUND",
    "INDEX",
    "CURRENCY",
    "FUTURE",
    "CRYPTOCURRENCY",
)
_INSTRUMENT_TYPES = frozenset(INSTRUMENT_TYPES)

_extra: tuple[Listing, ...] = ()
_merged: tuple[Listing, ...] | None = None


@cache
def _lock() -> threading.Lock:
    import threading

    return threading.Lock()


def valid_listing(entry: object) -> Listing | None:
    """Return the listing a ``{"symbol": ..., "type": ...}`` mapping describes.

    The name, exchange, region and currency are optional. ``None`` if the symbol or type is
    missing or the type is not one equiCast knows.
    """
    from equicast.screener._models import Listing

    if not isinstance(entry, dict):
        return None
    fields = {
        key: str(entry.get(key) or "").strip()
        for key in ("symbol", "name", "type", "exchange", "region", "currency")
    }
    kind = fields["type"].upper()
    if not fields["symbol"] or kind not in _INSTRUMENT_TYPES:
        return None
    return Listing(
        symbol=fields["symbol"].upper(),
        name=fields["name"],
        instrument_type=kind,
        exchange=fields["exchange"],
        region=fields["region"].lower(),
        currency=fields["currency"].upper(),
    )


def set_extra_listings(entries: Iterable[Listing]) -> None:
    """Add these listings to the shipped ones, replacing earlier extras."""
    global _extra, _merged
    with _lock():
        _extra = tuple(entries)
        _merged = None


def _shipped_listings() -> tuple[Listing, ...]:
    """Return the listings in the shipped files, in file order, skipping any invalid entry."""
    import tomllib

    found: list[Listing] = []
    for path in sorted(_BUNDLED_DIRECTORY.glob("*/*.toml")):
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        defaults = {key: data.get(key) for key in ("region", "type")}
        blocks: list[tuple[dict[str, Any], Any]] = [({}, data.get("symbols", []))]
        blocks += [
            ({k: v for k, v in group.items() if k != "symbols"}, group.get("symbols", []))
            for group in data.get("group", [])
        ]
        for shared, symbols in blocks:
            for symbol in symbols:
                listing = valid_listing({**defaults, **shared, "symbol": symbol})
                if listing is not None:
                    found.append(listing)
    return tuple(found)


def _all_listings() -> tuple[Listing, ...]:
    """Return every listing, shipped and added, one per symbol; an added one wins."""
    global _merged
    with _lock():
        if _merged is None:
            by_symbol = {item.symbol: item for item in _shipped_listings()}
            by_symbol.update({item.symbol: item for item in _extra})
            _merged = tuple(by_symbol.values())
        return _merged
