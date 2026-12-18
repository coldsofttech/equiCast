"""Writes of the general settings columns of the ``users`` table."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db.models import UserTable
    from equicast.models.settings import GeneralSettings


def _apply_general(user: UserTable, settings: GeneralSettings) -> None:
    """Copy the general settings onto the user row."""
    user.currency = settings.currency
    user.transaction_type = settings.transaction_type
    user.tax_residency = settings.tax_residency
    user.income_tax_band = settings.income_tax_band
    if settings.page_size is not None:
        user.page_size = settings.page_size
    if settings.holding_card_style is not None:
        user.holding_card_style = settings.holding_card_style
    if settings.dashboard_accounts_sort is not None:
        user.dashboard_accounts_sort = settings.dashboard_accounts_sort
    if settings.dashboard_goals_sort is not None:
        user.dashboard_goals_sort = settings.dashboard_goals_sort
