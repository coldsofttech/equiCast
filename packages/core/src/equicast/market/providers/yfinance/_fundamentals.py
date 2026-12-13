"""Loads the figures Yahoo Finance reports for an instrument."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.market import Fundamentals


def _ratio(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or not denominator:
        return None
    return numerator / denominator


def _dividends_last_year(ticker: Any) -> int:
    """Count the dividends paid in the last 12 months."""
    import pandas

    try:
        payments = ticker.dividends
        since = pandas.Timestamp.now(tz=payments.index.tz) - pandas.DateOffset(years=1)
        return int((payments.index >= since).sum())
    except Exception:
        return 0


def _load_fundamentals(symbol: str) -> Fundamentals | None:
    """Return the figures Yahoo Finance reports for a symbol, or ``None`` if it has none.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance  # type: ignore[import-untyped]

    from equicast.errors import MarketDataError
    from equicast.market import Fundamentals
    from equicast.market._values import _number

    try:
        ticker = yfinance.Ticker(symbol)
        info: dict[str, Any] = ticker.info or {}
    except Exception as exc:
        raise MarketDataError("could not load the figures from Yahoo Finance") from exc
    if not info.get("quoteType"):
        return None
    return Fundamentals(
        currency=str(info.get("currency") or ""),
        price=_number(info.get("regularMarketPrice") or info.get("currentPrice")),
        market_cap=_number(info.get("marketCap")),
        trailing_eps=_number(info.get("trailingEps")),
        trailing_pe=_number(info.get("trailingPE")),
        forward_pe=_number(info.get("forwardPE")),
        peg_ratio=_number(info.get("trailingPegRatio") or info.get("pegRatio")),
        price_to_book=_number(info.get("priceToBook")),
        price_to_sales=_number(info.get("priceToSalesTrailing12Months")),
        ev_to_ebitda=_number(info.get("enterpriseToEbitda")),
        forward_eps=_number(info.get("forwardEps")),
        free_cash_flow_per_share=_ratio(
            _number(info.get("freeCashflow")), _number(info.get("sharesOutstanding"))
        ),
        gross_margin=_number(info.get("grossMargins")),
        operating_margin=_number(info.get("operatingMargins")),
        profit_margin=_number(info.get("profitMargins")),
        return_on_equity=_number(info.get("returnOnEquity")),
        return_on_assets=_number(info.get("returnOnAssets")),
        debt_to_equity=_ratio(_number(info.get("debtToEquity")), 100.0),
        beta=_number(info.get("beta")),
        dividend_rate=_number(info.get("dividendRate")),
        payout_ratio=_number(info.get("payoutRatio")),
        dividends_last_year=_dividends_last_year(ticker),
        day_low=_number(info.get("regularMarketDayLow") or info.get("dayLow")),
        day_high=_number(info.get("regularMarketDayHigh") or info.get("dayHigh")),
        year_low=_number(info.get("fiftyTwoWeekLow")),
        year_high=_number(info.get("fiftyTwoWeekHigh")),
    )
