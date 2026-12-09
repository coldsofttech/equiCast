"""Moves quantity between an account and its pies."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from equicast._db._database import Database
    from equicast.models import PieHolding


class _MovesPart:
    """Moves quantity between an account and its pies."""

    def __init__(self, path: Path | Database | None = None) -> None:
        from equicast._db import AccountRepository, Database, PieRepository

        database = Database.of(path)
        self._accounts = AccountRepository(database)
        self._pies = PieRepository(database)

    def import_holding(
        self,
        user_id: int,
        account_id: int,
        pie_id: int,
        symbol: str,
        percent: float,
        price_of: Callable[[str], float | None] | None = None,
    ) -> list[PieHolding]:
        """Move a percentage of an account holding's quantity into the pie.

        The pie's targets never change; a symbol new to the pie starts at 0%.

        Raises:
            ValidationError: If the symbol or percentage is invalid, or there is no quantity.
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
            UnknownHoldingError: If the account does not hold the symbol.
        """
        return self._move(user_id, account_id, pie_id, symbol, percent, price_of, into_pie=True)

    def export_holding(
        self,
        user_id: int,
        account_id: int,
        pie_id: int,
        symbol: str,
        percent: float,
        price_of: Callable[[str], float | None] | None = None,
    ) -> list[PieHolding]:
        """Move a percentage of a pie holding's quantity into the account.

        The pie keeps the row and its target, even when its quantity reaches zero.

        Raises:
            ValidationError: If the symbol or percentage is invalid, or there is no quantity.
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
            UnknownHoldingError: If the pie does not hold the symbol.
        """
        return self._move(user_id, account_id, pie_id, symbol, percent, price_of, into_pie=False)

    def _move(
        self,
        user_id: int,
        account_id: int,
        pie_id: int,
        symbol: str,
        percent: float,
        price_of: Callable[[str], float | None] | None,
        *,
        into_pie: bool,
    ) -> list[PieHolding]:
        from math import isfinite

        from equicast.errors import ValidationError
        from equicast.pies._mapping import _holdings_from_rows

        symbol = symbol.strip().upper()
        if not symbol:
            raise ValidationError("symbol must not be empty")
        if not isfinite(percent) or percent <= 0 or percent > 100:
            raise ValidationError("percentage must be above 0 and at most 100")
        if abs(percent * 1e8 - round(percent * 1e8)) > 1e-4:
            raise ValidationError("percentage must have at most 8 decimals")
        self._require_pie(user_id, account_id, pie_id)
        rows = self._pies.move(account_id, pie_id, symbol, percent, into_pie=into_pie)
        return _holdings_from_rows(rows, price_of)

    def _require_pie(self, user_id: int, account_id: int, pie_id: int) -> None:
        from equicast.errors import UnknownPieError

        self._require_account(user_id, account_id)
        if self._pies.find(account_id, pie_id) is None:
            raise UnknownPieError("pie not found")

    def _require_account(self, user_id: int, account_id: int) -> None:
        from equicast.errors import UnknownAccountError

        if self._accounts.find(user_id, account_id) is None:
            raise UnknownAccountError("account not found")
