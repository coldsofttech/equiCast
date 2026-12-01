"""Loads the latest figures for many symbols from Yahoo Finance in one request."""

from typing import Any

from equicast_market import MarketDataError, RateLimitError, Snapshot
from equicast_market.logs import logger
from equicast_market.providers.yfinance.limits import rate_limited

QUOTE_PATH = "/v7/finance/quote"
# Yahoo's batch quote gives only the fields asked for once ``fields`` is set, so every field a
# snapshot uses is listed, with the sector and industry that are not in the default answer.
QUOTE_FIELDS = ",".join(
    (
        "symbol",
        "longName",
        "shortName",
        "exchange",
        "currency",
        "regularMarketPrice",
        "regularMarketChangePercent",
        "marketCap",
        "netAssets",
        "trailingPE",
        "dividendYield",
        "averageDailyVolume3Month",
        "sector",
        "industry",
    )
)


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float) or value != value:
        return None
    return float(value)


def snapshot_from_quote(quote: dict[str, Any]) -> Snapshot:
    """Return the figures in one quote of Yahoo Finance's batch quote."""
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
        sector=str(quote.get("sector") or ""),
        industry=str(quote.get("industry") or ""),
    )


def load_snapshots(symbols: list[str]) -> list[Snapshot]:
    """Return a snapshot for each symbol Yahoo Finance knows; the others are left out.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    from yfinance.const import _QUERY1_URL_  # type: ignore[import-untyped]
    from yfinance.data import YfData  # type: ignore[import-untyped]

    try:
        body = YfData().get_raw_json(
            f"{_QUERY1_URL_}{QUOTE_PATH}", params={"symbols": ",".join(symbols), "fields": QUOTE_FIELDS}
        )
        quotes: list[dict[str, Any]] = body["quoteResponse"]["result"] or []
    except Exception as exc:
        if rate_limited(exc):
            logger.warning("Yahoo Finance is limiting requests (quotes)")
            raise RateLimitError("Yahoo Finance is limiting requests") from exc
        logger.exception("could not load quotes for %d symbols", len(symbols))
        raise MarketDataError("could not load quotes from Yahoo Finance") from exc
    return [snapshot_from_quote(quote) for quote in quotes if quote.get("symbol")]
