"""Rate the risk of one holding."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.market import PriceBar
    from equicast.risk._models import RiskAnchor, RiskConfig, RiskRating, RiskSource


def rate_holding(
    bars: list[PriceBar],
    quote_type: str,
    category: str = "",
    name: str = "",
    beta: float | None = None,
) -> RiskRating:
    """Return the risk level of one holding.

    ``bars`` are its prices in its own currency, so exchange rate movements are not counted.
    ``quote_type``, ``category`` and ``name`` place it under an anchor, as for ``risk_anchor``.
    ``beta`` is only carried into the result. With no prices, or too short a history and no
    typical level, the rating has no level.
    """
    from equicast.metrics import MaxDrawdown
    from equicast.risk._anchors import risk_anchor
    from equicast.risk._config import risk_config
    from equicast.risk._history import _weekly_bars, _weekly_volatility
    from equicast.risk._models import RiskRating, RiskSource

    config = risk_config()
    anchor = risk_anchor(quote_type, category, name)
    weekly = _weekly_bars(bars, config.window_years)
    if not weekly:
        return RiskRating(
            None,
            config.not_rated,
            beta=beta,
            limited_data=True,
            type_label=anchor.label,
            lowest_level=anchor.lowest,
            highest_level=anchor.highest,
        )

    volatility = _weekly_volatility(weekly)
    fall = MaxDrawdown(config.window_years).calculate(weekly)
    drawdown = None if fall is None else abs(fall) * 100
    limited = len(weekly) - 1 < config.min_weeks
    anchored = False
    level: int | None
    source: RiskSource | None

    if anchor.fixed:
        level, source = anchor.lowest, RiskSource.FIXED
    elif limited or volatility is None or drawdown is None:
        level = anchor.typical
        source = None if level is None else RiskSource.TYPICAL
    else:
        level, source = _measured(config, volatility, drawdown)
        within = _within(anchor, level)
        if within != level:
            level, source, anchored = within, RiskSource.ANCHOR, True

    return RiskRating(
        level=level,
        name=config.not_rated if level is None else config.levels[level - 1].name,
        source=source,
        volatility=volatility,
        max_drawdown=drawdown,
        beta=beta,
        window_start=weekly[0].day,
        window_end=weekly[-1].day,
        limited_data=limited,
        anchored=anchored,
        type_label=anchor.label,
        lowest_level=anchor.lowest,
        highest_level=anchor.highest,
    )


def _measured(config: RiskConfig, volatility: float, drawdown: float) -> tuple[int, RiskSource]:
    """Return the level the history points to, raised when the worst fall is far above it."""
    from bisect import bisect_right

    from equicast.risk._models import RiskSource

    level = 1 + bisect_right(config.volatility_bounds, volatility)
    fall_level = 1 + bisect_right(config.drawdown_bounds, drawdown)
    if fall_level - level >= config.drawdown_raise_when_above:
        raised = min(7, level + config.drawdown_raise_by)
        if raised > level:
            return raised, RiskSource.DRAWDOWN
    return level, RiskSource.VOLATILITY


def _within(anchor: RiskAnchor, level: int) -> int:
    """Return the level moved into the anchor's permitted range."""
    if anchor.lowest is None or anchor.highest is None:
        return level
    return max(anchor.lowest, min(level, anchor.highest))
