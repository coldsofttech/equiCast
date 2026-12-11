"""What a set of holdings is really in. Percentages run from 0 to 100."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._allocation import SectorWeight, Weight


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
