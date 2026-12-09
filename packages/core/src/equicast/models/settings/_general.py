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
    """Currency, transaction type and tax details."""

    currency: str = "GBP"
    transaction_type: str = "average_cost"
    tax_residency: str = "UK"
    income_tax_band: str = "basic"
