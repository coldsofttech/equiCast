"""The user account model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    """A stored account."""

    id: int
    username: str
    first_name: str = ""
    last_name: str = ""
    picture: bytes | None = None
    picture_type: str | None = None
    currency: str = "GBP"
    transaction_type: str = "average_cost"
    tax_residency: str = "UK"
    income_tax_band: str = "basic"
    news_days: int = 30
    live_refresh_minutes: int = 5
    default_period: str = "1D"
    market_provider: str = "yahoo_finance"
    screener_show_all: bool = False
    risk_view: str = "single"
    page_size: int = 10
    holding_card_style: str = "normal"
    dashboard_accounts_sort: str = "value"
    dashboard_goals_sort: str = "order"
