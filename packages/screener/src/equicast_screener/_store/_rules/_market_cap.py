"""Which market caps are believable."""


def _max_market_cap() -> float:
    from equicast_screener._sync._settings import MAX_MARKET_CAP_USD

    return MAX_MARKET_CAP_USD


def _plausible(
    market_cap_usd: float | None,
    price: float | None = None,
    average_volume: float | None = None,
    currency: str = "",
    rate: float | None = None,
) -> float | None:
    """Return the market cap, or ``None`` for one that cannot be real.

    That is one larger than any company, or one far larger than what the stock trades: a company
    worth trillions that changes hands for a few hundred dollars a day is a data error.
    """
    from equicast_screener._currencies import _MINOR_DIVISORS
    from equicast_screener._duplicates import MIN_TURNOVER

    if market_cap_usd is None or market_cap_usd > _max_market_cap():
        return None
    if price is not None and average_volume is not None and rate is not None:
        traded = price * average_volume * rate / _MINOR_DIVISORS.get(currency, 1)
        if traded < market_cap_usd * MIN_TURNOVER:
            return None
    return market_cap_usd
