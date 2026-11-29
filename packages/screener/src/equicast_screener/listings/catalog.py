"""The shipped list of securities, plus any a caller adds.

The shipped list has one folder per region and one TOML file per kind. Each file, such as
``us/etfs.toml``, holds a ``region`` and a ``type``, then a ``[[group]]`` for each set of listings
that share an exchange or currency. A group's keys, and an entry's own, override the file's. One
entry per line keeps a change to the list easy to review. Entries a
caller adds with ``set_extra`` replace shipped ones with the same symbol, so a name or type can
be corrected without a release.
"""

import threading
import tomllib
from collections.abc import Iterable
from pathlib import Path

from equicast_screener.models import Listing

BUNDLED_DIRECTORY = Path(__file__).parent
INSTRUMENT_TYPES = frozenset(
    {"EQUITY", "ETF", "MUTUALFUND", "INDEX", "CURRENCY", "FUTURE", "CRYPTOCURRENCY"}
)

_lock = threading.Lock()
_extra: tuple[Listing, ...] = ()
_merged: tuple[Listing, ...] | None = None


def valid_listing(entry: object) -> Listing | None:
    """Return the listing a ``{"symbol": ..., "name": ..., "type": ...}`` mapping describes.

    ``None`` if the symbol, name or type is missing or the type is not one equiCast knows.
    """
    if not isinstance(entry, dict):
        return None
    fields = {
        key: str(entry.get(key) or "").strip()
        for key in ("symbol", "name", "type", "exchange", "region", "currency")
    }
    kind = fields["type"].upper()
    if not fields["symbol"] or not fields["name"] or kind not in INSTRUMENT_TYPES:
        return None
    return Listing(
        symbol=fields["symbol"].upper(),
        name=fields["name"],
        instrument_type=kind,
        exchange=fields["exchange"],
        region=fields["region"].lower(),
        currency=fields["currency"].upper(),
    )


def set_extra(entries: Iterable[Listing]) -> None:
    """Add these listings to the shipped ones, replacing earlier extras."""
    global _extra, _merged
    with _lock:
        _extra = tuple(entries)
        _merged = None


def shipped_listings() -> tuple[Listing, ...]:
    """Return the listings in the shipped files, in file order, skipping any invalid entry."""
    found: list[Listing] = []
    for path in sorted(BUNDLED_DIRECTORY.glob("*/*.toml")):
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        defaults = {key: data.get(key) for key in ("region", "type")}
        for group in data.get("group", []):
            shared = {**defaults, **{k: v for k, v in group.items() if k != "listings"}}
            for entry in group.get("listings", []):
                listing = valid_listing({**shared, **entry})
                if listing is not None:
                    found.append(listing)
    return tuple(found)


def all_listings() -> tuple[Listing, ...]:
    """Return every listing, shipped and added, one per symbol; an added one wins."""
    global _merged
    with _lock:
        if _merged is None:
            by_symbol = {item.symbol: item for item in shipped_listings()}
            by_symbol.update({item.symbol: item for item in _extra})
            _merged = tuple(by_symbol.values())
        return _merged
