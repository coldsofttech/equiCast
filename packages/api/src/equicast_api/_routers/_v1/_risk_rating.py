"""Gathers what core needs to rate a holding, and answers with a rating."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast import MarketSearch
    from equicast.market import InstrumentDetails
    from equicast.risk import RiskRating

    from equicast_api._schemas._v1 import RiskResponse
    from equicast_api._schemas._v1._risk import RiskReason

_FUND_TYPES = ("ETF", "MUTUALFUND")


def _category(market: MarketSearch, symbol: str, quote_type: str) -> str:
    """Return a fund's category, or nothing for other kinds or when it cannot be fetched."""
    if quote_type.upper() not in _FUND_TYPES:
        return ""
    from equicast.errors import MarketDataError

    try:
        return market.lookup_fund_facts(symbol).category
    except MarketDataError, ValueError:
        return ""


def _risk_response(rating: RiskRating) -> RiskResponse:
    from equicast.risk import risk_config

    from equicast_api._schemas._v1 import RiskResponse, RiskWindowResponse

    level = rating.level
    window = None
    if rating.window_start and rating.window_end:
        window = RiskWindowResponse(start=rating.window_start, end=rating.window_end)
    reason: RiskReason
    if rating.source:
        reason = rating.source.value
    elif window is None and rating.limited_data:
        reason = "no_history"
    else:
        reason = "limited_history" if rating.limited_data else "low_coverage"
    return RiskResponse(
        level=level,
        name=rating.name,
        description=None if level is None else risk_config().levels[level - 1].description,
        volatility=rating.volatility,
        drawdown=rating.max_drawdown,
        beta=rating.beta,
        window=window,
        reason=reason,
        limited_data=rating.limited_data,
        anchored=rating.anchored,
        type_label=rating.type_label,
        lowest_level=rating.lowest_level,
        highest_level=rating.highest_level,
    )


def _holding_risk(
    market: MarketSearch, details: InstrumentDetails, beta: float | None
) -> RiskResponse:
    """Rate one instrument from its own price history.

    Raises:
        equicast.market.MarketDataError: If the history cannot be fetched.
    """
    from equicast.risk import rate_holding

    category = _category(market, details.symbol, details.quote_type)
    bars = market.history(details.symbol)
    return _risk_response(rate_holding(bars, details.quote_type, category, details.name, beta))


def _risk_with_beta(market: MarketSearch, details: InstrumentDetails) -> RiskResponse:
    """Rate one instrument, using the beta the market has for it.

    Raises:
        equicast.market.MarketDataError: If the history or the figures cannot be fetched.
    """
    stats = market.stats(details.symbol)
    return _holding_risk(market, details, stats.beta if stats else None)
