"""Groups holdings by asset class and market cap band, from the market database only."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast_api._schemas._v1 import AllocationResponse

if TYPE_CHECKING:
    from equicast import Weight


def _response(weights: list[Weight], pending: bool = False) -> AllocationResponse:
    from equicast_api._routers._v1._users._accounts._sector_allocation import _weight

    return AllocationResponse(
        total=sum(w.value for w in weights),
        items=[_weight(w) for w in weights],
        pending=pending,
    )


def _asset_groups(symbols: list[str]) -> tuple[dict[str, str], bool]:
    """Return each symbol's asset class and whether some kinds are not stored yet."""
    from equicast import asset_class

    from equicast_api import _market_sync

    stored = _market_sync.stored_instruments(symbols)
    groups = {s: asset_class(stored.get(s.upper(), ("", ""))[0]) for s in symbols}
    return groups, any(s.upper() not in stored for s in symbols)


def _usd_rate(currency: str, quotes: dict[str, float]) -> float | None:
    """Return how many US dollars one main unit of the currency buys, if stored."""
    from equicast.imports import split_currency

    major = split_currency(currency)[0]
    return 1.0 if major == "USD" else quotes.get(f"{major}USD=X")


def _cap_groups(symbols: list[str], currency: str) -> tuple[dict[str, str], bool]:
    """Return each symbol's market cap band, and whether any figure is not stored yet.

    The cap is worked out in US dollars from the stored price currency and the stored FX rate.
    """
    from equicast import cap_band
    from equicast.imports import split_currency

    from equicast_api import _market_sync

    caps = _market_sync.stored_market_caps(symbols)
    prices = _market_sync.stored_quotes(symbols)
    currencies = {s.upper(): prices[s.upper()][0].currency for s in symbols if s.upper() in prices}
    pairs = {f"{split_currency(c or currency)[0]}USD=X" for c in currencies.values()}
    fx = {
        pair: found[0].price
        for pair, found in _market_sync.stored_quotes(sorted(pairs - {"USDUSD=X"})).items()
    }
    groups: dict[str, str] = {}
    for symbol in symbols:
        key = symbol.upper()
        cap = caps.get(key)
        rate = _usd_rate(currencies.get(key) or currency, fx)
        groups[symbol] = cap_band(cap * rate if cap is not None and rate else None)
    waiting = any(s.upper() not in caps for s in symbols) or any(
        _usd_rate(c or currency, fx) is None for c in currencies.values()
    )
    return groups, waiting
