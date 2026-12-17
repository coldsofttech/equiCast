"""FundFacts model."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FundFacts:
    """What a vendor says about an ETF or fund itself; any of it may be missing."""

    family: str = ""
    category: str = ""
    expense_ratio: float | None = None  # in percent a year, e.g. 0.03 for 0.03%
    inception: float | None = None  # when the fund launched, in Unix seconds
    beta: float | None = None  # 3-year beta for an ETF or fund, 5-year for a stock
    net_assets: float | None = None  # total assets of the fund, in its own currency
