"""Market status and prices: live, daily and intraday."""

from datetime import UTC, date, datetime
from typing import Annotated, Literal

from equicast.market import Provider
from fastapi import APIRouter, HTTPException, Query, status

from equicast_api import _market_sync
from equicast_api._routers._v1._market._common import SEARCH_ERRORS, Guid, Live, Market, live_key
from equicast_api._routers._v1._market._market_errors import market_errors
from equicast_api._routers._v1._market._params import ProviderHeader, Symbol
from equicast_api._schemas._v1 import (
    CloseResponse,
    HistoryResponse,
    IntradayResponse,
    LiveQuoteResponse,
    MarketStatusResponse,
)

router = APIRouter()


@router.get(
    "/{symbol}/market-status",
    summary="Get whether an instrument's market is open",
    responses=SEARCH_ERRORS,
)
def get_instrument_market_status(
    market: Market,
    symbol: Symbol,
) -> MarketStatusResponse:
    """Return whether the regular trading session is open now; null if the vendor does not say."""
    with market_errors():
        is_open = market.market_open(symbol)
    return MarketStatusResponse(open=is_open)


def _updated(as_of: str) -> datetime | None:
    """Return when a stored price was reported, in UTC, or ``None`` if it is not a time."""
    try:
        when = datetime.fromisoformat(as_of)
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=UTC)


@router.get(
    "/{symbol}/live",
    summary="Get an instrument's live price",
    responses=SEARCH_ERRORS,
)
def get_instrument_live_price(
    live: Live,
    guid: Guid,
    symbol: Symbol,
    refresh_minutes: Annotated[
        int, Query(ge=1, le=60, description="Minutes between refreshes.")
    ] = 5,
    x_market_provider: ProviderHeader = Provider.YAHOO_FINANCE,
) -> LiveQuoteResponse:
    """Return the latest price in the market database, kept up to date by its background sync.

    Only a symbol with no stored price yet is watched and fetched from the vendor once, so the
    price is null until that first refresh lands. The request never waits on the vendor.
    """
    if not symbol.strip():
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, detail="symbol must not be empty"
        )
    stored = _market_sync.stored_quotes([symbol]).get(symbol.upper())
    if stored is None:
        quote, updated = live.watch(live_key(guid, x_market_provider), symbol, refresh_minutes)
    else:
        quote, updated = stored[0], _updated(stored[1])
    if quote is None:
        return LiveQuoteResponse(
            price=None, previous_close=None, change_percent=None, updated=updated
        )
    previous = quote.previous_close
    return LiveQuoteResponse(
        price=quote.price,
        previous_close=previous,
        change_percent=(quote.price / previous - 1) if previous else None,
        currency=quote.currency,
        updated=updated,
    )


@router.get(
    "/{symbol}/history",
    summary="Get an instrument's price history",
    responses=SEARCH_ERRORS,
)
def get_instrument_history(
    market: Market,
    symbol: Symbol,
    start: Annotated[date | None, Query(description="First day to include.")] = None,
    end: Annotated[date | None, Query(description="Last day to include.")] = None,
) -> HistoryResponse:
    """Return the daily open, high, low and close the vendor has, oldest first.

    Every day is returned unless `start` or `end` narrow it, which keeps a long history small.
    """
    with market_errors():
        bars = market.history(symbol)
    if start is not None or end is not None:
        bars = [
            bar
            for bar in bars
            if (start is None or bar.day >= start) and (end is None or bar.day <= end)
        ]
    return HistoryResponse(
        dates=[bar.day.isoformat() for bar in bars],
        open=[bar.open for bar in bars],
        high=[bar.high for bar in bars],
        low=[bar.low for bar in bars],
        close=[bar.close for bar in bars],
    )


@router.get(
    "/{symbol}/close",
    summary="Get an instrument's close on a day",
    responses=SEARCH_ERRORS,
)
def get_instrument_close(
    market: Market,
    symbol: Symbol,
    on: Annotated[date, Query(alias="date", description="The day to price.")],
    currency: Annotated[str, Query(max_length=10, description="The instrument's currency.")] = "",
    to: Annotated[str, Query(max_length=10, description="The currency to convert to.")] = "",
) -> CloseResponse:
    """Return the close on the day, or on the last trading day before it.

    `fx_rate` is the close of the pair from `currency` to `to` on the same day, and is only
    filled when both are given and differ. Days before the vendor's history get its first bar.
    """

    def close_on(ticker: str) -> tuple[date, float] | None:
        from bisect import bisect_right

        bars = market.history(ticker)
        at = bisect_right([bar.day for bar in bars], on)
        found = bars[at - 1] if at else (bars[0] if bars else None)
        return (found.day, found.close) if found and found.close > 0 else None

    with market_errors():
        found = close_on(symbol)
        rate = None
        if found and currency and to and currency.upper() != to.upper():
            pair = close_on(f"{currency.upper()}{to.upper()}=X")
            rate = pair[1] if pair else None
    if found is None:
        return CloseResponse(date=None, close=None)
    return CloseResponse(date=found[0], close=found[1], fx_rate=rate)


@router.get(
    "/{symbol}/intraday",
    summary="Get an instrument's intraday prices",
    responses=SEARCH_ERRORS,
)
def get_instrument_intraday(
    market: Market,
    symbol: Symbol,
    interval: Annotated[
        Literal["1h", "5m"],
        Query(description="Bar size: hourly for six months, or five-minute for 60 days."),
    ] = "1h",
) -> IntradayResponse:
    """Return the last six months of hourly prices, or 60 days of five-minute ones, oldest first.

    The bars come from the market database. Only a symbol with none stored yet is fetched from the
    vendor, and it is queued so that the background sync keeps it from then on.
    """
    series = _market_sync.stored_intraday(symbol, interval)
    if series is None:
        with market_errors():
            series = market.intraday(symbol, interval)
    return IntradayResponse(
        times=[bar.time.isoformat() for bar in series.bars],
        open=[bar.open for bar in series.bars],
        high=[bar.high for bar in series.bars],
        low=[bar.low for bar in series.bars],
        close=[bar.close for bar in series.bars],
        session_start=series.session_start,
        session_end=series.session_end,
    )
