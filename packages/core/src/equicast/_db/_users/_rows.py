"""A user as read from the database."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from equicast._db.models import UserTable


class UserRow(NamedTuple):
    """A ``users`` row."""

    id: int
    username: str
    salt: bytes
    password_hash: bytes
    first_name: str = ""
    last_name: str = ""
    picture: bytes | None = None
    picture_type: str | None = None
    currency: str = "GBP"
    transaction_type: str = "average_cost"
    tax_residency: str = "UK"
    income_tax_band: str = "basic"
    news_days: int = 30
    market_provider: str = "yahoo_finance"
    live_refresh_minutes: int = 5
    default_period: str = "1D"
    guid: str = ""
    screener_show_all: bool = False
    risk_view: str = "single"
    page_size: int = 10
    holding_card_style: str = "normal"
    dashboard_accounts_sort: str = "value"
    dashboard_goals_sort: str = "order"


def _user_row(user: UserTable) -> UserRow:
    return UserRow(
        user.id,
        user.username,
        user.salt,
        user.password_hash,
        user.first_name,
        user.last_name,
        user.picture,
        user.picture_type,
        user.currency,
        user.transaction_type,
        user.tax_residency,
        user.income_tax_band,
        user.news_days,
        user.market_provider,
        user.live_refresh_minutes,
        user.default_period,
        user.guid,
        user.screener_show_all,
        user.risk_view,
        user.page_size,
        user.holding_card_style,
        user.dashboard_accounts_sort,
        user.dashboard_goals_sort,
    )
