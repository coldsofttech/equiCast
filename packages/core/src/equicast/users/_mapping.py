from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db import UserRow
    from equicast.models import User


def _user_from_row(row: UserRow) -> User:
    from equicast.models import User

    return User(
        id=row.id,
        username=row.username,
        first_name=row.first_name,
        last_name=row.last_name,
        picture=row.picture,
        picture_type=row.picture_type,
        currency=row.currency,
        transaction_type=row.transaction_type,
        tax_residency=row.tax_residency,
        income_tax_band=row.income_tax_band,
        news_days=row.news_days,
        market_provider=row.market_provider,
        live_refresh_minutes=row.live_refresh_minutes,
        default_period=row.default_period,
        screener_show_all=row.screener_show_all,
        risk_view=row.risk_view,
        page_size=row.page_size,
        holding_card_style=row.holding_card_style,
        dashboard_accounts_sort=row.dashboard_accounts_sort,
        dashboard_goals_sort=row.dashboard_goals_sort,
    )
