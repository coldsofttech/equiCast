"""Rate the risk of a pie or an account from its holdings' combined history."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast.market import PriceBar
    from equicast.risk._models import RiskConfig, RiskRating
    from equicast.risk._portfolio_models import PortfolioRisk, RiskPosition


def rate_portfolio(positions: Iterable[RiskPosition]) -> PortfolioRisk:
    """Return the risk level of a pie or account.

    Today's weights are applied to the holdings' weekly returns over the weeks they share, in the
    base currency, and the combined series is rated like a holding, without permitted ranges.
    Positions in the same symbol are added up, so give every direct holding and pie slice.
    Holdings with no rating or too little history are left out and lower the coverage.
    """
    from dataclasses import replace

    from equicast.risk._config import risk_config
    from equicast.risk._history import _weekly_bars
    from equicast.risk._portfolio_models import PortfolioHolding, PortfolioRisk
    from equicast.risk._rating import rate_holding
    from equicast.risk._series import _common_returns, _in_base

    config = risk_config()
    merged = _merged(positions)
    total = sum(item.value for item in merged)
    holdings: list[PortfolioHolding] = []
    series: list[list[PriceBar]] = []
    for item in merged:
        rating = rate_holding(list(item.bars), item.quote_type, item.category, item.name)
        weekly = _weekly_bars(_in_base(item.bars, item.rates), config.window_years)
        measured = (
            rating.level is not None and not rating.limited_data and len(weekly) > config.min_weeks
        )
        holdings.append(
            PortfolioHolding(
                item.symbol, item.name, item.value, item.value / total * 100, rating, measured
            )
        )
        if measured:
            series.append(weekly)

    coverage = sum(item.share for item in holdings if item.measured)
    if not series or coverage < config.min_coverage_percent - 1e-9:
        return PortfolioRisk(_not_rated(config), coverage, tuple(holdings))

    weeks, returns = _common_returns(series)
    values = [item.value for item in holdings if item.measured]
    weights = [value / sum(values) for value in values]
    combined = tuple(
        sum(weight * change for weight, change in zip(weights, week, strict=True))
        for week in zip(*returns, strict=True)
    )
    if len(combined) < config.min_weeks:
        return PortfolioRisk(_not_rated(config, limited=True), coverage, tuple(holdings))

    own = iter(returns)
    holdings = [
        replace(item, returns=tuple(next(own))) if item.measured else item for item in holdings
    ]
    return PortfolioRisk(_rate(config, weeks, combined), coverage, tuple(holdings), combined)


def _merged(positions: Iterable[RiskPosition]) -> list[RiskPosition]:
    """Return one position for each symbol with a value, adding the values up."""
    from dataclasses import replace

    found: dict[str, RiskPosition] = {}
    for item in positions:
        if item.value > 0:
            known = found.get(item.symbol)
            found[item.symbol] = (
                item if known is None else replace(known, value=known.value + item.value)
            )
    return list(found.values())


def _not_rated(config: RiskConfig, limited: bool = False) -> RiskRating:
    from equicast.risk._models import RiskRating

    return RiskRating(None, config.not_rated, limited_data=limited)


def _rate(config: RiskConfig, weeks: list[PriceBar], returns: tuple[float, ...]) -> RiskRating:
    """Rate the combined weekly returns by their volatility and worst fall."""
    from itertools import accumulate
    from operator import mul

    from equicast.risk._history import _annualised
    from equicast.risk._models import RiskRating
    from equicast.risk._rating import _measured

    index = list(accumulate((1 + change for change in returns), mul, initial=1.0))
    peaks = accumulate(index, max)
    drawdown = max(1 - value / peak for value, peak in zip(index, peaks, strict=True)) * 100
    volatility = _annualised(returns)
    level, source = _measured(config, volatility, drawdown)
    return RiskRating(
        level=level,
        name=config.levels[level - 1].name,
        source=source,
        volatility=volatility,
        max_drawdown=drawdown,
        window_start=weeks[0].day,
        window_end=weeks[-1].day,
    )
