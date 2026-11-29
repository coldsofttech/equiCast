"""Loads the latest figures for many symbols from Yahoo Finance in one request."""

from typing import Any

from equicast_market import MarketDataError, Snapshot

QUOTE_PATH = "/v7/finance/quote"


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
            f"{_QUERY1_URL_}{QUOTE_PATH}", params={"symbols": ",".join(symbols)}
        )
        quotes: list[dict[str, Any]] = body["quoteResponse"]["result"] or []
    except Exception as exc:
        raise MarketDataError("could not load quotes from Yahoo Finance") from exc
    return [snapshot_from_quote(quote) for quote in quotes if quote.get("symbol")]
