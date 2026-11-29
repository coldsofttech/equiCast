"""Fundamentals model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Fundamentals:
    """The figures a vendor reports about one security; any of them may be missing."""

    currency: str = ""
    price: float | None = None
    market_cap: float | None = None
    trailing_eps: float | None = None
    trailing_pe: float | None = None
    forward_pe: float | None = None
    peg_ratio: float | None = None
    price_to_book: float | None = None
    price_to_sales: float | None = None
    ev_to_ebitda: float | None = None
    forward_eps: float | None = None
    free_cash_flow_per_share: float | None = None
    gross_margin: float | None = None
    operating_margin: float | None = None
    profit_margin: float | None = None
    return_on_equity: float | None = None
    return_on_assets: float | None = None
    debt_to_equity: float | None = None
    beta: float | None = None
    dividend_rate: float | None = None
    payout_ratio: float | None = None
    dividends_last_year: int = 0
    day_low: float | None = None
    day_high: float | None = None
    year_low: float | None = None
    year_high: float | None = None
