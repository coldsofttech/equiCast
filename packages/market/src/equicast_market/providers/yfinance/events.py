"""Loads the earnings, analyst rating changes and splits Yahoo Finance has for an instrument."""

from typing import Any

from equicast_market import (
    EarningsEvent,
    MarketDataError,
    MarketEvent,
    RatingEvent,
    SplitEvent,
)
from equicast_market.values import number, text

# Yahoo refuses more earnings dates than this in one request.
_EARNINGS_LIMIT = 100

# Yahoo quote types of funds, which report no earnings.
_MUTUAL_FUND = "MUTUALFUND"
_FUND_TYPES = {"ETF", _MUTUAL_FUND}


def _day(stamp: Any) -> Any:
    """Return the calendar day of a Yahoo timestamp, in the exchange's own time zone."""
    return stamp.date()


def _quote_type(ticker: Any) -> str:
    """Return Yahoo's quote type of the ticker; an unreachable lookup gives an empty one."""
    try:
        return str((ticker.info or {}).get("quoteType") or "").upper()
    except Exception:
        return ""


def _earnings(frame: Any) -> list[MarketEvent]:
    return [
        EarningsEvent(
            date=_day(stamp),
            eps_estimate=number(row.get("EPS Estimate")),
            reported_eps=number(row.get("Reported EPS")),
            surprise_pct=number(row.get("Surprise(%)")),
        )
        for stamp, row in frame.iterrows()
    ]


def _ratings(frame: Any) -> list[MarketEvent]:
    return [
        RatingEvent(
            date=_day(stamp),
            firm=text(row.get("Firm")),
            action=text(row.get("Action")),
            from_grade=text(row.get("FromGrade")),
            to_grade=text(row.get("ToGrade")),
            price_target_action=text(row.get("priceTargetAction")),
            # Yahoo reports 0 where a rating has no target, such as a first rating's prior one.
            prior_price_target=number(row.get("priorPriceTarget")) or None,
            current_price_target=number(row.get("currentPriceTarget")) or None,
        )
        for stamp, row in frame.iterrows()
    ]


def _splits(series: Any) -> list[MarketEvent]:
    found: list[MarketEvent] = []
    for stamp, ratio in series.items():
        value = number(ratio)
        if value:
            found.append(SplitEvent(date=_day(stamp), ratio=value))
    return found


def load_events(symbol: str) -> list[MarketEvent]:
    """Return the earnings, rating changes and splits Yahoo Finance has, oldest first.

    Earnings are not requested for a fund, which reports none, nor splits for a mutual fund,
    which has none. A kind Yahoo has none of is left out rather than failing.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached for any of the kinds.
    """
    import yfinance

    ticker = yfinance.Ticker(symbol)
    quote_type = _quote_type(ticker)
    loaders: list[tuple[Any, Any]] = [(ticker.get_upgrades_downgrades, _ratings)]
    if quote_type != _MUTUAL_FUND:
        loaders.append((ticker.get_splits, _splits))
    if quote_type not in _FUND_TYPES:
        loaders.insert(0, (lambda: ticker.get_earnings_dates(limit=_EARNINGS_LIMIT), _earnings))
    events: list[MarketEvent] = []
    failures = 0
    for load, convert in loaders:
        try:
            data = load()
            if data is not None and len(data) > 0:
                events.extend(convert(data))
        except Exception:
            failures += 1
    if failures == len(loaders):
        raise MarketDataError("could not load the events from Yahoo Finance")
    return sorted(events, key=lambda event: event.date)
