"""The shapes that go into and come out of rating a pie or an account."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from equicast.market import PriceBar
    from equicast.risk._models import RiskRating


@dataclass(frozen=True)
class RiskPosition:
    """One holding of a pie or account.

    ``value`` is today's, in the base currency. ``bars`` are its prices in its own currency and
    ``rates`` the exchange rate history into the base currency, left empty when they are the same.
    """

    symbol: str
    value: float
    bars: Sequence[PriceBar]
    quote_type: str
    category: str = ""
    name: str = ""
    rates: Sequence[PriceBar] = ()


@dataclass(frozen=True)
class PortfolioHolding:
    """One holding within a rated pie or account.

    ``share`` is its percentage of the total value and ``rating`` its own rating. ``measured``
    says it is part of the combined series, and ``returns`` are its weekly returns in that series.
    """

    symbol: str
    name: str
    value: float
    share: float
    rating: RiskRating
    measured: bool
    returns: tuple[float, ...] = ()


@dataclass(frozen=True)
class PortfolioRisk:
    """The risk of a pie or account. ``coverage`` is the percentage of value that was measured."""

    rating: RiskRating
    coverage: float
    holdings: tuple[PortfolioHolding, ...]
    returns: tuple[float, ...] = ()

    @property
    def unrated(self) -> tuple[PortfolioHolding, ...]:
        """The holdings left out of the combined series."""
        return tuple(item for item in self.holdings if not item.measured)
