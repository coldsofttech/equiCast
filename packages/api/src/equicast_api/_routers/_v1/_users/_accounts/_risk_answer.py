"""Builds the risk answer shared by a pie and an account."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast import MarketSearch
    from equicast.market import PriceBar, Snapshot
    from equicast.risk import PortfolioHolding, PortfolioRisk, RiskPosition

    from equicast_api._schemas._v1 import (
        PortfolioRiskResponse,
        RiskCompositionResponse,
        RiskContributorResponse,
        UnratedHoldingResponse,
    )
    from equicast_api._schemas._v1._risk import UnratedReason


def _snapshots(market: MarketSearch, symbols: list[str]) -> dict[str, Snapshot]:
    """Return the vendor snapshot of each known symbol, by upper-case symbol, in one request."""
    from equicast.errors import MarketDataError

    try:
        found = market.snapshots(symbols)
    except MarketDataError, ValueError:
        return {}
    return {s.symbol.upper(): s for s in found}


def _currency_of(snapshot: Snapshot | None, base: str) -> str | None:
    """Return the major currency a symbol is priced in, ``base`` if none is given, or ``None``."""
    from equicast.imports import split_currency

    if snapshot is None:
        return None
    return split_currency(snapshot.currency)[0] if snapshot.currency else base


def _history(market: MarketSearch, symbol: str) -> list[PriceBar]:
    from equicast.errors import MarketDataError

    try:
        return market.history(symbol)
    except MarketDataError, ValueError:
        return []


def _positions_to_rate(
    values: dict[str, float], market: MarketSearch, base: str
) -> tuple[list[RiskPosition], set[str]]:
    """Return a position for each priced holding, and the symbols with no exchange rate."""
    from dataclasses import replace

    from equicast.errors import MarketDataError
    from equicast.risk import RiskPosition

    from equicast_api._routers._v1._risk_rating import _category

    snapshots = _snapshots(market, list(values))
    rates: dict[str, list[PriceBar]] = {base: []}
    positions: list[RiskPosition] = []
    unconverted: set[str] = set()
    for symbol, value in values.items():
        snapshot = snapshots.get(symbol.upper())
        # The batch quote already carries the kind and the name, so only a symbol it left out
        # or gave no kind for is looked up on its own.
        if snapshot is not None and snapshot.quote_type:
            quote_type, name = snapshot.quote_type, snapshot.name
        else:
            try:
                details = market.details(symbol)
            except MarketDataError, ValueError:
                details = None
            quote_type = details.quote_type if details else ""
            name = details.name if details else ""
        bars = _history(market, symbol)
        currency = _currency_of(snapshot, base)
        if currency and currency not in rates:
            rates[currency] = _history(market, f"{currency}{base}=X")
        converting = rates.get(currency) if currency else None
        if bars and currency != base and not converting:
            # Core reads empty rates as "same currency". A zero rate leaves the holding out of
            # the combined series, while it keeps its own rating.
            converting = [replace(bars[0], close=0)]
            unconverted.add(symbol)
        positions.append(
            RiskPosition(
                symbol=symbol,
                value=value,
                bars=bars,
                quote_type=quote_type,
                category=_category(market, symbol, quote_type),
                name=name,
                rates=converting or (),
            )
        )
    return positions, unconverted


def _unrated(item: PortfolioHolding, unconverted: set[str]) -> UnratedHoldingResponse:
    from equicast_api._schemas._v1 import UnratedHoldingResponse

    rating = item.rating
    reason: UnratedReason
    if rating.window_start is None:
        reason = "no_history"
    elif rating.level is not None and not rating.limited_data and item.symbol in unconverted:
        reason = "no_exchange_rate"
    else:
        reason = "limited_history"
    return UnratedHoldingResponse(
        symbol=item.symbol, name=item.name, value=item.value, percent=item.share, reason=reason
    )


def _level_name(level: int | None) -> str:
    from equicast.risk import risk_config

    config = risk_config()
    return config.not_rated if level is None else config.levels[level - 1].name


def _insights(
    found: PortfolioRisk,
) -> tuple[list[RiskCompositionResponse], list[RiskContributorResponse]] | None:
    """Return the Pro composition and contributors, or ``None`` when locked."""
    from equicast.risk import risk_insights

    from equicast_api._schemas._v1 import RiskCompositionResponse, RiskContributorResponse

    data: dict[str, Any] | None = risk_insights(found)
    if data is None:
        return None
    try:
        return (
            [
                RiskCompositionResponse(
                    level=row["level"],
                    name=_level_name(row["level"]),
                    value=row["value"],
                    percent=row["share"],
                )
                for row in data["composition"]
            ],
            [
                RiskContributorResponse.model_validate({**row, "percent": row["weight"]})
                for row in data["contributors"]
            ],
        )
    except IndexError, KeyError, TypeError, ValueError:
        # An add-on that answers in another shape must not break the free answer.
        import logging

        logging.getLogger(__name__).warning("Ignoring the add-on's insights", exc_info=True)
        return None


def _portfolio_risk(
    values: dict[str, float | None], market: MarketSearch, base: str
) -> PortfolioRiskResponse:
    """Rate holdings worth ``values`` in ``base``, ``None`` marking those with no price."""
    from equicast.risk import rate_portfolio

    from equicast_api._routers._v1._risk_rating import _risk_response
    from equicast_api._schemas._v1 import PortfolioRiskResponse, UnratedHoldingResponse

    priced = {symbol: value for symbol, value in values.items() if value}
    positions, unconverted = _positions_to_rate(priced, market, base)
    found = rate_portfolio(positions)
    answer = _risk_response(found.rating).model_dump()
    if not found.holdings:
        answer["reason"] = "no_history"
    unrated = [_unrated(item, unconverted) for item in found.unrated]
    unrated += [
        UnratedHoldingResponse(symbol=symbol, value=None, percent=None, reason="no_price")
        for symbol, value in values.items()
        if value is None
    ]
    insights = _insights(found)
    composition, contributors = insights or (None, None)
    return PortfolioRiskResponse(
        **answer,
        total=sum(priced.values()),
        coverage=found.coverage,
        unrated=unrated,
        pro_locked=insights is None,
        composition=composition,
        contributors=contributors,
    )
