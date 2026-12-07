"""CompanyProfile model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast_market._models._officer import Officer


@dataclass(frozen=True)
class CompanyProfile:
    """What a vendor says about the company behind a security; any of it may be missing."""

    description: str = ""
    sector: str = ""
    industry: str = ""
    website: str = ""
    address: str = ""
    country: str = ""
    region: str = ""
    employees: int | None = None
    first_trade_date: str = ""
    ceos: tuple[Officer, ...] = ()
