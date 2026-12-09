"""Name the asset class and market cap band of an instrument."""

from __future__ import annotations

from equicast._config import _catalog as catalog

#: The group of an instrument the vendor has no type or market cap for.
_UNKNOWN: str = catalog._section("fallback_names", catalog._MARKET)["unknown"]


def asset_class(quote_type: str) -> str:
    """Return a friendly name for the vendor's quote type, such as ``Stocks`` for ``EQUITY``."""
    from equicast._config import _catalog as catalog

    names = catalog._section("asset_class_names", catalog._MARKET)
    return names.get(quote_type.upper(), "") or _UNKNOWN


def cap_bands() -> list[str]:
    """Return the market cap band names, largest first, then ``Unknown``."""
    from equicast._config import _catalog as catalog

    bands = catalog._section("market_cap_bands", catalog._MARKET)["bands"]
    return [band["name"] for band in bands] + [_UNKNOWN]


def cap_band(market_cap_usd: float | None) -> str:
    """Return the band a market cap in US dollars falls in, or ``Unknown`` when it is not known."""
    from equicast._config import _catalog as catalog

    if market_cap_usd is None or market_cap_usd < 0:
        return _UNKNOWN
    for band in catalog._section("market_cap_bands", catalog._MARKET)["bands"]:
        if market_cap_usd >= band["min"]:
            return str(band["name"])
    return _UNKNOWN
