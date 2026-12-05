"""Reads and writes of a user's Screener scope: ``scope_rules`` and the scope columns of ``users``."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from equicast.db.database import Database


class ScopeRow(NamedTuple):
    """A saved scope: the Everything switch, the limit, the growth years and each rule's ``(field, values)``."""

    everything: bool
    limit: int | None
    growth_years: int
    rules: tuple[tuple[str, tuple[str, ...]], ...]


class ScopeRepository:
    """Store the Screener scope of users."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def get(self, user_id: int) -> ScopeRow | None:
        """Return the user's saved scope, or ``None`` if they never saved one."""
        from sqlalchemy import select

        from equicast.db.models import ScopeRuleTable, UserTable

        with self._database.session() as session:
            user = session.get(UserTable, user_id)
            if user is None or not user.scope_saved:
                return None
            rules = session.execute(
                select(ScopeRuleTable.field, ScopeRuleTable.values)
                .where(ScopeRuleTable.user_id == user_id)
                .order_by(ScopeRuleTable.id)
            )
            return ScopeRow(
                user.scope_everything,
                user.scope_limit,
                user.scope_growth_years,
                tuple((field, tuple(values)) for field, values in rules),
            )

    def set(self, user_id: int, scope: ScopeRow) -> bool:
        """Replace the user's scope and return whether the user exists."""
        from sqlalchemy import delete

        from equicast.db.models import ScopeRuleTable, UserTable

        with self._database.session() as session:
            user = session.get(UserTable, user_id)
            if user is None:
                return False
            user.scope_saved = True
            user.scope_everything = scope.everything
            user.scope_limit = scope.limit
            user.scope_growth_years = scope.growth_years
            session.execute(delete(ScopeRuleTable).where(ScopeRuleTable.user_id == user_id))
            session.add_all(
                ScopeRuleTable(user_id=user_id, field=field, values=list(values))
                for field, values in scope.rules
            )
            session.commit()
            return True
