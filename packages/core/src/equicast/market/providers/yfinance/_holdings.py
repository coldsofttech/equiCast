"""Loads what Yahoo Finance says an ETF or mutual fund holds."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.market import AssetAllocation, FundHolding, FundHoldings, SectorWeight


def _load_fund_holdings(symbol: str) -> FundHoldings | None:
    """Return a fund's holdings, sectors and asset classes, or ``None`` if Yahoo has none.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance  # type: ignore[import-untyped]
    from yfinance.exceptions import YFDataException  # type: ignore[import-untyped]

    from equicast.errors import MarketDataError
    from equicast.market import FundHoldings

    try:
        data = yfinance.Ticker(symbol).funds_data
        found = FundHoldings(
            top_holdings=_top_holdings(data.top_holdings),
            sector_weights=_sector_weights(data.sector_weightings),
            asset_allocation=_asset_allocation(data.asset_classes),
        )
    except YFDataException:
        return None  # not a fund, or one Yahoo has no data for
    except Exception as exc:
        raise MarketDataError("could not load the fund holdings from Yahoo Finance") from exc
    return None if found == FundHoldings() else found


def _percent(fraction: Any) -> float:
    """Return Yahoo's fraction as a percentage; anything unusable is 0."""
    import math

    try:
        value = float(fraction)
    except (TypeError, ValueError):
        return 0.0
    return round(value * 100, 4) if math.isfinite(value) and value > 0 else 0.0


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _top_holdings(table: Any) -> tuple[FundHolding, ...]:
    """Return the rows of Yahoo's table (indexed by symbol), largest first."""
    from equicast.market import FundHolding

    if table is None:
        return ()
    found = []
    for symbol, row in table.iterrows():
        ticker, name = _text(symbol), _text(row.get("Name"))
        weight = _percent(row.get("Holding Percent"))
        if weight and (ticker or name):
            found.append(FundHolding(ticker, name or ticker, weight))
    return tuple(sorted(found, key=lambda holding: holding.weight, reverse=True))


def _sector_weights(weightings: Any) -> tuple[SectorWeight, ...]:
    """Return the sectors the fund has money in, largest first, under the app's names."""
    from equicast.market import SectorWeight
    from equicast.market._settings import _FUND_SECTORS

    found = [
        SectorWeight(_FUND_SECTORS.get(key) or key.replace("_", " ").title(), weight)
        for key, fraction in (weightings or {}).items()
        if (weight := _percent(fraction))
    ]
    return tuple(sorted(found, key=lambda sector: sector.weight, reverse=True))


def _asset_allocation(classes: Any) -> AssetAllocation | None:
    """Return the split by asset class; preferred and convertible positions count as other."""
    from equicast.market import AssetAllocation

    if not classes:
        return None
    others = ("preferredPosition", "convertiblePosition", "otherPosition")
    found = AssetAllocation(
        stocks=_percent(classes.get("stockPosition")),
        bonds=_percent(classes.get("bondPosition")),
        cash=_percent(classes.get("cashPosition")),
        other=round(sum(_percent(classes.get(key)) for key in others), 4),
    )
    return None if found == AssetAllocation() else found
