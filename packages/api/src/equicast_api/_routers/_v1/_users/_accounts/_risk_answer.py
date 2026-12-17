"""Builds the risk answer shared by a pie and an account."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.market import PriceBar
    from equicast.risk import PortfolioHolding, PortfolioRisk, RiskPosition

    from equicast_api._schemas._v1 import (
        PortfolioRiskResponse,
        RiskCompositionResponse,
        RiskContributorResponse,
        UnratedHoldingResponse,
    )
    from equicast_api._schemas._v1._risk import UnratedReason


def _bars_of(series: tuple[list[str], list[float]] | None) -> list[PriceBar]:
    """Return stored ``(days, closes)`` as price bars, which the rating reads only the close of."""
    from datetime import date

    from equicast.market import PriceBar

    if not series:
        return []
    days, closes = series
    pairs = zip(days, closes, strict=True)
    return [PriceBar(date.fromisoformat(d), c, c, c, c, 0) for d, c in pairs]


def _currencies(symbols: list[str], base: str) -> dict[str, str | None]:
    """Return the major currency each symbol is priced in, ``base`` if none is stored with it."""
    from equicast.imports import split_currency

    from equicast_api import _market_sync

    quotes = _market_sync.stored_quotes(symbols)
    found: dict[str, str | None] = {}
    for symbol in symbols:
        quote = quotes.get(symbol.upper())
        if quote is None:
            found[symbol.upper()] = None
        else:
            currency = quote[0].currency
            found[symbol.upper()] = split_currency(currency)[0] if currency else base
    return found


def _positions_to_rate(values: dict[str, float], base: str) -> tuple[list[RiskPosition], set[str]]:
    """Return a position for each priced holding, and the symbols with no exchange rate.

    Everything is read from the market database in a few bulk reads. A holding it has nothing for
    is queued for the background sync and is left unrated until that has stored it.
    """
    from dataclasses import replace

    from equicast.risk import RiskPosition

    from equicast_api import _market_sync
    from equicast_api._routers._v1._risk_rating import _FUND_TYPES

    symbols = list(values)
    currencies = _currencies(symbols, base)
    kinds = _market_sync.stored_instruments(symbols)
    funds = [s for s in symbols if kinds.get(s.upper(), ("", ""))[0].upper() in _FUND_TYPES]
    categories = _market_sync.stored_fund_categories(funds)
    closes = _market_sync.stored_closes(symbols)
    pairs = {c: f"{c}{base}=X" for c in set(currencies.values()) if c and c != base}
    stored_rates = _market_sync.stored_closes(list(pairs.values()))
    rates = {c: _bars_of(stored_rates.get(pair.upper())) for c, pair in pairs.items()}
    positions: list[RiskPosition] = []
    unconverted: set[str] = set()
    for symbol, value in values.items():
        key = symbol.upper()
        quote_type, name = kinds.get(key, ("", ""))
        bars = _bars_of(closes.get(key))
        currency = currencies[key]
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
                category=categories.get(key, ""),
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


def _portfolio_risk(values: dict[str, float | None], base: str) -> PortfolioRiskResponse:
    """Rate holdings worth ``values`` in ``base``, ``None`` marking those with no price."""
    from equicast.risk import rate_portfolio

    from equicast_api._routers._v1._risk_rating import _risk_response
    from equicast_api._schemas._v1 import PortfolioRiskResponse, UnratedHoldingResponse

    priced = {symbol: value for symbol, value in values.items() if value}
    positions, unconverted = _positions_to_rate(priced, base)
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
