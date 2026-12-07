"""Small lookups for filling the Screener: a company's website and about a year of prices.

Each is one light request that Yahoo Finance answers in a fraction of a second. Unlike the other
provider methods they are not held to one request a second, so the caller decides how many run at
once; a failed request is retried a couple of times, with a pause that grows.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_market import FundFacts, PriceBar


def _get(path: str, symbol: str, params: dict[str, Any]) -> dict[str, Any] | None:
    """Return Yahoo Finance's answer for a symbol, or ``None`` if it does not know the symbol.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached, after a few tries.
        RateLimitError: If Yahoo Finance is limiting requests.
    """
    import random
    import time
    from urllib.parse import quote

    from yfinance.const import _QUERY1_URL_  # type: ignore[import-untyped]
    from yfinance.data import YfData  # type: ignore[import-untyped]

    from equicast_market import MarketDataError, RateLimitError
    from equicast_market.config import BULK_RETRIES, BULK_RETRY_SECONDS
    from equicast_market.logs import logger
    from equicast_market.providers.yfinance.limits import rate_limited

    url = f"{_QUERY1_URL_}{path}{quote(symbol, safe='^=-.')}"
    for attempt in range(BULK_RETRIES + 1):
        try:
            body: dict[str, Any] = YfData().get_raw_json(url, params=params)
            return body
        except Exception as exc:
            if "404" in str(exc):
                return None
            # Trying again at once only adds to the load; the caller waits and tries again.
            if rate_limited(exc):
                logger.warning("Yahoo Finance is limiting requests (%s)", symbol)
                raise RateLimitError("Yahoo Finance is limiting requests") from exc
            if attempt == BULK_RETRIES:
                logger.exception("could not load %s for %s, retries exhausted", path, symbol)
                raise MarketDataError("could not load the figures from Yahoo Finance") from exc
            logger.warning("could not load %s for %s (try %d): %s", path, symbol, attempt + 1, exc)
            time.sleep(BULK_RETRY_SECONDS * 2**attempt * random.uniform(0.5, 1.0))  # noqa: S311
    raise AssertionError("unreachable")  # pragma: no cover


def load_website(symbol: str) -> str:
    """Return the website of a company, or of the family of a fund; empty if there is none.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached.
    """
    from equicast_market.config import SUMMARY_PATH
    from equicast_market.families.fund import fund_family_website
    from equicast_market.values import text

    body = _get(SUMMARY_PATH, symbol, {"modules": "assetProfile,fundProfile,quoteType"})
    found = ((body or {}).get("quoteSummary") or {}).get("result") or []
    if not found:
        return ""
    info = found[0]
    asset = info.get("assetProfile") or {}
    fund = info.get("fundProfile") or {}
    kind = info.get("quoteType") or {}
    return text(asset.get("website")) or fund_family_website(
        text(fund.get("family")), text(kind.get("longName")), text(kind.get("shortName"))
    )


def load_fund_facts(symbol: str) -> FundFacts:
    """Return the family, category, yearly cost and launch date of a fund; empty if unknown.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached.
    """
    from equicast_market.config import SUMMARY_PATH
    from equicast_market.models import FundFacts
    from equicast_market.values import number, text

    body = _get(SUMMARY_PATH, symbol, {"modules": "fundProfile,defaultKeyStatistics"})
    found = ((body or {}).get("quoteSummary") or {}).get("result") or []
    if not found:
        return FundFacts()
    fund = found[0].get("fundProfile") or {}
    stats = found[0].get("defaultKeyStatistics") or {}
    fees = fund.get("feesExpensesInvestment") or {}
    cost = number((fees.get("annualReportExpenseRatio") or {}).get("raw"))
    launched = number((stats.get("fundInceptionDate") or {}).get("raw"))
    # A fund reports its 3-year beta, a stock its 5-year one.
    beta = number((stats.get("beta3Year") or {}).get("raw"))
    if beta is None:
        beta = number((stats.get("beta") or {}).get("raw"))
    return FundFacts(
        family=text(fund.get("family")),
        category=text(fund.get("categoryName")),
        expense_ratio=None if cost is None else round(cost * 100, 4),
        inception=launched,
        beta=beta,
    )


def _at(values: Any, index: int) -> float | None:
    if not isinstance(values, list) or index >= len(values):
        return None
    value = values[index]
    return float(value) if isinstance(value, int | float) and value == value else None


def load_recent_history(symbol: str, years: int = 1) -> list[PriceBar]:
    """Return about ``years`` years and a month of daily bars, oldest first; none if empty.

    Prices are adjusted for splits and dividends, as in the full history.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached.
    """
    from datetime import UTC, datetime, timedelta

    from equicast_market import PriceBar
    from equicast_market.config import CHART_PATH, HISTORY_DAYS

    now = datetime.now(UTC)
    body = _get(
        CHART_PATH,
        symbol,
        {
            "period1": int((now - timedelta(days=HISTORY_DAYS + 365 * (years - 1))).timestamp()),
            "period2": int(now.timestamp()),
            "interval": "1d",
            "includeAdjustedClose": "true",
        },
    )
    found = ((body or {}).get("chart") or {}).get("result") or []
    if not found:
        return []
    chart = found[0]
    indicators = chart.get("indicators") or {}
    prices = (indicators.get("quote") or [{}])[0]
    adjusted = ((indicators.get("adjclose") or [{}])[0]).get("adjclose") or prices.get("close")
    bars: list[PriceBar] = []
    for index, stamp in enumerate(chart.get("timestamp") or []):
        close = _at(prices.get("close"), index)
        adjusted_close = _at(adjusted, index)
        if close is None or adjusted_close is None or close <= 0:
            continue
        factor = adjusted_close / close
        bars.append(
            PriceBar(
                day=datetime.fromtimestamp(stamp, UTC).date(),
                open=(_at(prices.get("open"), index) or close) * factor,
                high=(_at(prices.get("high"), index) or close) * factor,
                low=(_at(prices.get("low"), index) or close) * factor,
                close=adjusted_close,
                volume=_at(prices.get("volume"), index) or 0.0,
            )
        )
    return bars
