"""FundHoldings model: what an ETF or mutual fund holds. Weights are percentages of the fund."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import datetime


@dataclass(frozen=True)
class FundHolding:
    """One of a fund's largest holdings; the symbol is empty if the vendor gives none."""

    symbol: str
    name: str
    weight: float


@dataclass(frozen=True)
class SectorWeight:
    """How much of a fund is in one sector."""

    sector: str
    weight: float


@dataclass(frozen=True)
class AssetAllocation:
    """How a fund splits between asset classes."""

    stocks: float = 0.0
    bonds: float = 0.0
    cash: float = 0.0
    other: float = 0.0


@dataclass(frozen=True)
class FundHoldings:
    """A fund's largest holdings, sectors and asset classes; any of them may be missing."""

    top_holdings: tuple[FundHolding, ...] = ()
    sector_weights: tuple[SectorWeight, ...] = ()
    asset_allocation: AssetAllocation | None = None
    as_of: datetime.date | None = None  # when the vendor says the figures were taken
