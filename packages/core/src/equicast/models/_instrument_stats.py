"""The key figures of a security."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PriceRange:
    """The lowest and highest price over a period."""

    low: float
    high: float


@dataclass(frozen=True)
class InstrumentStats:
    """The key figures for one security. Ratios are fractions; any figure may be missing."""

    currency: str = ""
    price: float | None = None
    market_cap: float | None = None
    pe_ratio: float | None = None
    beta: float | None = None
    volatility: float | None = None
    dividend_yield: float | None = None
    dividend_rate: float | None = None
    dividend_frequency: str | None = None
    payout_ratio: float | None = None
    forward_pe: float | None = None
    peg_ratio: float | None = None
    price_to_book: float | None = None
    price_to_sales: float | None = None
    ev_to_ebitda: float | None = None
    trailing_eps: float | None = None
    forward_eps: float | None = None
    free_cash_flow_per_share: float | None = None
    gross_margin: float | None = None
    operating_margin: float | None = None
    profit_margin: float | None = None
    return_on_equity: float | None = None
    return_on_assets: float | None = None
    debt_to_equity: float | None = None
    sharpe_ratio: float | None = None
    max_drawdown: float | None = None
    day: PriceRange | None = None
    year: PriceRange | None = None
