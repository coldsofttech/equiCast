"""Puts together the latest figures of watched symbols from bulk quotes and stored charts."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from equicast.holdings._valuation import Valuer, _QuoteOf
    from equicast.market import Snapshot
    from equicast.screener import ScreenerRow
    from equicast.watchlists._quote import WatchlistQuote

# How many weekly closes back each change is measured from.
_WEEK = 1
_MONTH = 4
_YEAR = 52


def watchlist_quotes(
    symbols: Sequence[str],
    *,
    snapshots: Callable[[list[str]], list[Snapshot]],
    rows: Mapping[str, ScreenerRow],
    rate_of: _QuoteOf,
    currency: str,
    added: Mapping[str, tuple[float, str]] | None = None,
    native: bool = False,
) -> list[WatchlistQuote]:
    """Return the figures of each symbol, in the order given.

    ``snapshots`` is asked for many symbols at once, never one by one. ``rows`` are the stored
    figures that give the charts. ``currency`` is the user's, and ``rate_of`` is asked only for
    the exchange rates into it, as ``(rate, currency)``.
    ``added`` gives each symbol's price when it was added, as ``(price, currency)``.
    With ``native`` nothing is converted: each figure stays as the market quotes it, as suits
    indices and currency pairs.

    Raises:
        equicast.market.MarketDataError: If ``snapshots`` cannot reach the vendor.
    """
    from equicast.holdings._valuation import Valuer
    from equicast.screener._sync._settings import BATCH_SIZE

    found: dict[str, Snapshot] = {}
    for start in range(0, len(symbols), BATCH_SIZE):
        batch = list(symbols[start : start + BATCH_SIZE])
        found.update({item.symbol.upper(): item for item in snapshots(batch)})

    def quote_of(symbol: str) -> tuple[float, str] | None:
        # Watched symbols are priced from the bulk quotes; only exchange rates are asked for.
        item = found.get(symbol.upper())
        if item is None:
            return None if symbol in symbols else rate_of(symbol)
        return None if item.price is None else (item.price, item.currency)

    valuer = Valuer(quote_of, currency)
    if not native:
        valuer.warm(symbols)
    then = added or {}
    return [
        _quote(
            symbol,
            found.get(symbol.upper()),
            rows.get(symbol.upper()),
            valuer,
            then.get(symbol),
            native,
        )
        for symbol in symbols
    ]


def _change(price: float | None, trend: Sequence[float], weeks: int) -> float | None:
    """Return the percent change since ``weeks`` weekly closes before the latest one."""
    if price is None or len(trend) < max(weeks, 1):
        return None
    # A year of weeks holds 52 closes, so a year is measured from the oldest of them.
    before = trend[max(len(trend) - 1 - weeks, 0)]
    return (price / before - 1) * 100 if before > 0 else None


def _since(price: float | None, currency: str, added: tuple[float, str] | None) -> float | None:
    """Return the percent change since added, if both prices are in the same currency."""
    from equicast.imports import split_currency

    if price is None or added is None or added[0] <= 0:
        return None
    major, divisor = split_currency(currency)
    then_major, then_divisor = split_currency(added[1])
    if major != then_major:
        return None
    return (price / divisor / (added[0] / then_divisor) - 1) * 100


def _quote(
    symbol: str,
    snapshot: Snapshot | None,
    row: ScreenerRow | None,
    valuer: Valuer,
    added: tuple[float, str] | None,
    native: bool = False,
) -> WatchlistQuote:
    from equicast.imports import split_currency
    from equicast.watchlists._quote import WatchlistQuote

    trend = row.trend if row else ()
    if snapshot is None:
        return WatchlistQuote(
            symbol,
            name=row.name if row else "",
            trend=trend,
            history_pending=not trend,
            instrument_type=row.instrument_type if row else "",
            website=row.website if row else "",
        )
    price = snapshot.price
    major, divisor = split_currency(snapshot.currency or valuer.currency)
    own = snapshot.currency if native else valuer.currency
    foreign = not native and major != valuer.currency
    converted = price if native else valuer.price(symbol) if price else None
    # What one unit of the market's quote, such as a penny, is worth in the user's currency.
    factor = converted / price if converted is not None and price else None

    def convert(value: float | None) -> float | None:
        return None if value is None or factor is None else value * factor

    # The chart may reach further back than the year the high and low are of.
    year = trend[-_YEAR:]
    closes = (*year, price) if year and price is not None else year
    market_cap = snapshot.market_cap
    return WatchlistQuote(
        symbol=symbol,
        name=snapshot.name,
        currency=own,
        price=converted,
        base_currency=major if foreign else "",
        base_price=price / divisor if foreign and price is not None else None,
        change_day_pct=snapshot.change_percent,
        change_1w_pct=_change(price, trend, _WEEK),
        change_1m_pct=_change(price, trend, _MONTH),
        change_1y_pct=_change(price, trend, _YEAR),
        # The vendor gives the market cap in main units (pounds), even where prices are in pence.
        market_cap=convert(None if market_cap is None else market_cap * divisor),
        pe_ratio=snapshot.pe_ratio,
        dividend_yield=snapshot.dividend_yield,
        week52_low=convert(min(closes) if closes else None),
        week52_high=convert(max(closes) if closes else None),
        trend=trend,
        history_pending=not trend,
        instrument_type=row.instrument_type if row else "",
        website=row.website if row else "",
        since_added_pct=_since(price, snapshot.currency, added),
    )
