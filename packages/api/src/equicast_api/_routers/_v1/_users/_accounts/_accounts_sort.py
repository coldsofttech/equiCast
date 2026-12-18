"""How the accounts page is ordered: the sortable columns and their sort keys."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast import Account

    from equicast_api._schemas._v1 import AccountResponse

_SortBy = Literal["name", "type", "vendor", "value", "profit", "profit_pct", "pies", "holdings"]
_Order = Literal["asc", "desc"]

# Columns known from the account itself, so the accounts can be ordered before any is valued.
_PLAIN: dict[str, Callable[[Account], Any]] = {
    "name": lambda a: a.name.casefold(),
    "type": lambda a: a.account_type.casefold(),
    "vendor": lambda a: (a.vendor or "").casefold(),
}

# Columns that come from what an account holds, so every account must be valued first.
_VALUED: dict[str, Callable[[AccountResponse], Any]] = {
    "value": lambda r: r.value or 0,
    "profit": lambda r: r.profit or 0,
    "profit_pct": lambda r: r.profit_pct or 0,
    "pies": lambda r: r.pies_count or 0,
    "holdings": lambda r: r.holdings_count or 0,
}


def _needs_valuing(sort: str | None) -> bool:
    """Return whether ordering by this column needs every account valued."""
    return sort in _VALUED


def _order_accounts(accounts: list[Account], sort: str | None, order: str) -> list[Account]:
    """Return the accounts ordered by a plain column, or as they are for any other."""
    if sort not in _PLAIN:
        return accounts
    return sorted(accounts, key=_PLAIN[sort], reverse=order == "desc")


def _order_valued(items: list[AccountResponse], sort: str, order: str) -> list[AccountResponse]:
    """Return the valued accounts ordered by a valued column."""
    return sorted(items, key=_VALUED[sort], reverse=order == "desc")
