"""Writes of the market data settings columns of the ``users`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db.models import UserTable
    from equicast.models.settings import MarketSettings


def _apply_market(user: UserTable, settings: MarketSettings) -> None:
    """Copy the market data settings onto the user row."""
    user.market_provider = settings.market_provider
    user.news_days = settings.news_days
    user.default_period = settings.default_period
    user.live_refresh_minutes = settings.live_refresh_minutes
    if settings.screener_show_all is not None:
        user.screener_show_all = settings.screener_show_all
    if settings.risk_view is not None:
        user.risk_view = settings.risk_view
