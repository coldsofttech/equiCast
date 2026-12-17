"""Loads the latest figures for many symbols from Yahoo Finance in one request."""

from __future__ import annotations

import typing as _typing

if _typing.TYPE_CHECKING:
    from equicast.market import Snapshot

__all__ = ["snapshot_from_quote"]


def _number(value: _typing.Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float) or value != value:
        return None
    return float(value)


def snapshot_from_quote(quote: dict[str, _typing.Any]) -> Snapshot:
    """Return the figures in one quote of Yahoo Finance's batch quote."""
    from equicast.market import Snapshot

    return Snapshot(
        symbol=str(quote["symbol"]),
        name=str(quote.get("longName") or quote.get("shortName") or ""),
        exchange=str(quote.get("exchange") or ""),
        currency=str(quote.get("currency") or ""),
        price=_number(quote.get("regularMarketPrice")),
        change_percent=_number(quote.get("regularMarketChangePercent")),
        # A fund has no market cap; its size is its net assets.
        market_cap=_number(quote.get("marketCap")) or _number(quote.get("netAssets")),
        pe_ratio=_number(quote.get("trailingPE")),
        dividend_yield=_number(quote.get("dividendYield")),
        average_volume=_number(quote.get("averageDailyVolume3Month")),
        volume_24h=_number(quote.get("volume24Hr")),
        circulating_supply=_number(quote.get("circulatingSupply")),
        expiry=_number(quote.get("expireDate")),
        open_interest=_number(quote.get("openInterest")),
        sector=str(quote.get("sector") or ""),
        industry=str(quote.get("industry") or ""),
        quote_type=str(quote.get("quoteType") or ""),
        price_time=_number(quote.get("regularMarketTime")),
    )


def _load_snapshots(symbols: list[str]) -> list[Snapshot]:
    """Return a snapshot for each symbol Yahoo Finance knows; the others are left out.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    from yfinance.const import _QUERY1_URL_  # type: ignore[import-untyped]
    from yfinance.data import YfData  # type: ignore[import-untyped]

    from equicast.errors import MarketDataError, RateLimitError
    from equicast.market._logs import _logger
    from equicast.market._settings import _QUOTE_FIELDS, _QUOTE_PATH
    from equicast.market.providers.yfinance._limits import _rate_limited

    try:
        body = YfData().get_raw_json(
            f"{_QUERY1_URL_}{_QUOTE_PATH}",
            params={"symbols": ",".join(symbols), "fields": _QUOTE_FIELDS},
        )
        quotes: list[dict[str, _typing.Any]] = body["quoteResponse"]["result"] or []
    except Exception as exc:
        if _rate_limited(exc):
            _logger.warning("Yahoo Finance is limiting requests (quotes)")
            raise RateLimitError("Yahoo Finance is limiting requests") from exc
        _logger.exception("could not load quotes for %d symbols", len(symbols))
        raise MarketDataError("could not load quotes from Yahoo Finance") from exc
    return [snapshot_from_quote(quote) for quote in quotes if quote.get("symbol")]
