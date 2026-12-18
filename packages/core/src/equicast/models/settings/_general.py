"""How an account shows and works out its numbers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Currency:
    """A currency an account can choose."""

    code: str
    name: str
    symbol: str


@dataclass(frozen=True)
class Choice:
    """A named choice, such as a transaction type or a tax residency."""

    code: str
    name: str


@dataclass(frozen=True)
class IncomeTaxBand:
    """An income tax band an account can choose, with its rate in percent."""

    code: str
    name: str
    rate: int


@dataclass(frozen=True)
class GeneralSettings:
    """Currency, transaction type, tax details, rows per page, card style and dashboard sort.

    A page size, holding card style (``normal`` or ``slim``), dashboard accounts sort or dashboard
    goals sort left out keeps the stored one.
    """

    currency: str = "GBP"
    transaction_type: str = "average_cost"
    tax_residency: str = "UK"
    income_tax_band: str = "basic"
    page_size: int | None = None
    holding_card_style: str | None = None
    dashboard_accounts_sort: str | None = None
    dashboard_goals_sort: str | None = None
