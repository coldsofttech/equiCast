"""What a set of holdings is really in. Percentages run from 0 to 100."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date

    from equicast.holdings._allocation import SectorWeight, Weight


@dataclass(frozen=True)
class Unclassified:
    """A holding, or part of one, that could not be classified, and why.

    The reason is ``no_price`` (its value is then ``None``), ``no_data``, or ``unavailable`` when
    the vendor could not be reached.
    """

    symbol: str
    value: float | None
    reason: str


@dataclass(frozen=True)
class Coverage:
    """How much of the priced value is in each kind of classification."""

    direct: float = 0.0
    funds: float = 0.0
    non_equity: float = 0.0
    unclassified: float = 0.0


@dataclass(frozen=True)
class Contribution:
    """What one holding puts into one sector.

    ``symbol`` is the holding itself, so a fund's symbol when ``via_fund``. ``industry`` is empty
    via a fund, as a fund's holdings carry none.
    """

    symbol: str
    sector: str
    industry: str
    value: float
    via_fund: bool


@dataclass(frozen=True)
class Diversification:
    """Priced value split into sectors, non-equity buckets and what could not be classified.

    A sector's percentage is of the value classified into sectors; a bucket's is of ``total``.
    The sectors, buckets and unclassified values add up to ``total``.
    """

    total: float
    sectors: list[SectorWeight]
    buckets: list[Weight]
    unclassified: list[Unclassified]
    coverage: Coverage
    contributions: list[Contribution] = field(default_factory=list)
    names: dict[str, str] = field(default_factory=dict)  # each holding's full name, if known
    as_of: date | None = None  # the oldest fund figures used
    stale: bool = False
