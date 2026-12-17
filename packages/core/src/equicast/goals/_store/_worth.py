"""What the accounts and pies behind goals are worth."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast._db._database import Database
    from equicast.goals._progress import _Key
    from equicast.holdings._valuation import Valuer


class _WorthPart:
    """Looks up the user's accounts and pies, and values them."""

    def __init__(self, database: Database) -> None:
        from equicast._db import AccountRepository, HoldingRepository, PieRepository

        self._accounts = AccountRepository(database)
        self._holdings = HoldingRepository(database)
        self._pies = PieRepository(database)

    def _owned(self, user_id: int) -> tuple[set[int], dict[int, int]]:
        """Return the user's account ids, and their pie ids with each pie's account."""
        accounts = {row.id for row in self._accounts.for_user(user_id)}
        pies = {pie.id: a for a in accounts for pie in self._pies.for_account(a)}
        return accounts, pies

    def _worth(
        self, user_id: int, keys: Iterable[_Key], valuer: Valuer
    ) -> dict[_Key, tuple[float, int]]:
        """Return each account's or pie's value and how many of its holdings are unpriced.

        An account is its own holdings and those of its pies.
        """
        wanted = set(keys)
        _, pies = self._owned(user_id)
        held = {a: self._holdings.for_account(a) for a, _ in wanted if a is not None}
        pie_ids = {p for _, p in wanted if p is not None}
        pie_ids.update(pie for pie, account in pies.items() if account in held)
        items = {pie: self._pies.holdings(pie) for pie in pie_ids}
        valuer.warm(
            [h.ticker for rows in held.values() for h in rows]
            + [i.symbol for rows in items.values() for i in rows]
        )
        pie_values = {
            pie: [valuer.position(i.symbol, i.quantity, i.average_price) for i in rows]
            for pie, rows in items.items()
        }
        found: dict[_Key, tuple[float, int]] = {}
        for account_id, pie_id in wanted:
            if account_id is not None:
                values = [
                    valuer.position(h.ticker, h.quantity, h.average_price) for h in held[account_id]
                ]
                values += [v for p, a in pies.items() if a == account_id for v in pie_values[p]]
            else:
                values = pie_values.get(pie_id, []) if pie_id is not None else []
            found[account_id, pie_id] = (
                sum(v.value for v in values),
                sum(v.price is None for v in values),
            )
        return found
