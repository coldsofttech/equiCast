"""Pies kept in an investment account."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.pies._store._moves import _MovesPart

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from equicast.models import Pie, PieHolding


class _PieStore(_MovesPart):
    """Add and list the pies of a user's accounts."""

    def add(
        self,
        user_id: int,
        account_id: int,
        name: str,
        description: str = "",
        icon: str | None = None,
    ) -> Pie:
        """Add a pie to one of the user's accounts.

        Raises:
            ValidationError: If the name is empty or a value is too long.
            UnknownAccountError: If the user has no account with this id.
            PieExistsError: If the account already has a pie with this name.
        """
        from equicast.pies._mapping import _pie_from_row
        from equicast.pies._validation import _validate

        name, description, icon = _validate(name, description, icon)
        self._require_account(user_id, account_id)
        return _pie_from_row(self._pies.add(account_id, name, description, icon))

    def for_account(self, user_id: int, account_id: int) -> list[Pie]:
        """Return the account's pies, oldest first.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        from equicast.pies._mapping import _pie_from_row

        self._require_account(user_id, account_id)
        return [_pie_from_row(row) for row in self._pies.for_account(account_id)]

    def get(self, user_id: int, account_id: int, pie_id: int) -> Pie:
        """Return one of the account's pies.

        Raises:
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
        """
        from equicast.errors import UnknownPieError
        from equicast.pies._mapping import _pie_from_row

        self._require_account(user_id, account_id)
        row = self._pies.find(account_id, pie_id)
        if row is None:
            raise UnknownPieError("pie not found")
        return _pie_from_row(row)

    def update(
        self,
        user_id: int,
        account_id: int,
        pie_id: int,
        name: str,
        description: str = "",
        icon: str | None = None,
    ) -> Pie:
        """Store new details for a pie.

        Raises:
            ValidationError: If the name is empty or a value is too long.
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
            PieExistsError: If the account already has another pie with this name.
        """
        from equicast.errors import UnknownPieError
        from equicast.pies._mapping import _pie_from_row
        from equicast.pies._validation import _validate

        name, description, icon = _validate(name, description, icon)
        self._require_account(user_id, account_id)
        row = self._pies.update(account_id, pie_id, name, description, icon)
        if row is None:
            raise UnknownPieError("pie not found")
        return _pie_from_row(row)

    def delete(self, user_id: int, account_id: int, pie_id: int) -> None:
        """Delete a pie and its allocations, if none of its holdings has a quantity.

        Raises:
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
            PieNotEmptyError: If a holding in the pie still has a quantity.
        """
        from equicast.errors import PieNotEmptyError

        self._require_pie(user_id, account_id, pie_id)
        if self._pies.has_quantity(pie_id):
            raise PieNotEmptyError("this pie still holds a quantity; export it before deleting")
        self._pies.delete(pie_id)

    def holdings(
        self,
        user_id: int,
        account_id: int,
        pie_id: int,
        price_of: Callable[[str], float | None] | None = None,
    ) -> list[PieHolding]:
        """Return the pie's holdings with target, actual weight and drift, oldest first.

        ``price_of`` returns the latest price of a symbol, or ``None`` if it is unknown; it is
        asked only about holdings that have a quantity.

        Raises:
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
        """
        from equicast.pies._mapping import _holdings_from_rows

        self._require_pie(user_id, account_id, pie_id)
        return _holdings_from_rows(self._pies.holdings(pie_id), price_of)

    def holdings_by_pie(
        self,
        user_id: int,
        account_id: int,
        price_of: Callable[[str], float | None] | None = None,
    ) -> dict[int, list[PieHolding]]:
        """Return the holdings of every pie of the account, by pie id, in one database read.

        Raises:
            UnknownAccountError: If the user has no account with this id.
        """
        from equicast.pies._mapping import _holdings_from_rows

        pies = self.for_account(user_id, account_id)
        rows = self._pies.holdings_by_pie(account_id)
        return {pie.id: _holdings_from_rows(rows.get(pie.id, []), price_of) for pie in pies}

    def replace_holdings(
        self,
        user_id: int,
        account_id: int,
        pie_id: int,
        allocations: Iterable[tuple[str, float]],
        price_of: Callable[[str], float | None] | None = None,
    ) -> list[PieHolding]:
        """Store the pie's allocations as one set and return its holdings.

        The set replaces the current one: symbols already in the pie keep their quantity and
        price, new ones start at zero, and nothing is stored unless every rule holds.

        Raises:
            ValidationError: If a symbol is empty or repeated, an allocation is not above 0 and
                at most 100 with up to 2 decimals, or a non-empty set does not total 100%.
            UnknownAccountError: If the user has no account with this id.
            UnknownPieError: If the account has no pie with this id.
            PieHoldingInUseError: If a symbol left out still has a quantity.
        """
        from equicast.pies._mapping import _holdings_from_rows
        from equicast.pies._validation import _validate_allocations

        cleaned = _validate_allocations(allocations)
        self._require_pie(user_id, account_id, pie_id)
        rows = self._pies.replace_allocations(pie_id, cleaned)
        return _holdings_from_rows(rows, price_of)
