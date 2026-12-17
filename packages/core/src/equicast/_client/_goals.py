"""A signed-in user's goals."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import builtins
    from collections.abc import Iterable

    from equicast._client._scope import _Scope
    from equicast._db._database import Database
    from equicast.holdings._valuation import Valuer
    from equicast.models import Goal, GoalProgress, GoalSource


class Goals:
    """Save towards targets funded by shares of accounts and pies."""

    def __init__(self, database: Database, scope: _Scope) -> None:
        from equicast.goals._store._store import _GoalStore

        self._store = _GoalStore(database)
        self._scope = scope

    def list(self) -> builtins.list[Goal]:
        """Return the goals in order."""
        return self._store._all(self._scope.id)

    def get(self, goal_id: int) -> Goal:
        """Return one goal."""
        return self._store._get(self._scope.id, goal_id)

    def add(
        self,
        name: str,
        purpose: str,
        target_amount: float,
        target_date: str | None = None,
        custom_purpose: str = "",
        description: str = "",
        sources: Iterable[GoalSource] = (),
        icon: str | None = None,
    ) -> Goal:
        """Create a goal."""
        return self._store._create(
            self._scope.id,
            name,
            purpose,
            target_amount,
            target_date,
            custom_purpose,
            description,
            sources,
            icon,
        )

    def update(
        self,
        goal_id: int,
        name: str,
        purpose: str,
        target_amount: float,
        target_date: str | None = None,
        custom_purpose: str = "",
        description: str = "",
        icon: str | None = None,
    ) -> Goal:
        """Change a goal's details."""
        return self._store._change(
            self._scope.id,
            goal_id,
            name,
            purpose,
            target_amount,
            target_date,
            custom_purpose,
            description,
            icon,
        )

    def set_sources(self, goal_id: int, sources: Iterable[GoalSource]) -> Goal:
        """Replace the accounts and pies that fund a goal."""
        return self._store._set_sources(self._scope.id, goal_id, sources)

    def delete(self, goal_id: int) -> None:
        """Delete a goal."""
        self._store._remove(self._scope.id, goal_id)

    def reorder(self, goal_ids: builtins.list[int]) -> builtins.list[Goal]:
        """Place the goals in the order given."""
        return self._store._order(self._scope.id, goal_ids)

    def archive(self, goal_id: int) -> Goal:
        """Archive a goal."""
        return self._store._archive(self._scope.id, goal_id)

    def unarchive(self, goal_id: int) -> Goal:
        """Bring back an archived goal."""
        return self._store._unarchive(self._scope.id, goal_id)

    def reopen(self, goal_id: int) -> Goal:
        """Make an achieved goal active again."""
        return self._store._reopen(self._scope.id, goal_id)

    def funded_by(
        self, account_id: int | None = None, pie_id: int | None = None
    ) -> builtins.list[Goal]:
        """Return the goals an account, or a pie, funds."""
        return self._store._funding(self._scope.id, account_id, pie_id)

    def progress(self, valuer: Valuer) -> builtins.list[GoalProgress]:
        """Return every goal's progress at the valuer's prices.

        An active goal that has reached its target is recorded as achieved.
        """
        return self._store._all_progress(self._scope.id, valuer)

    def progress_of(self, goal_id: int, valuer: Valuer) -> GoalProgress:
        """Return one goal's progress at the valuer's prices, valuing only what it draws on.

        Raises:
            UnknownGoalError: If the user has no goal with this id.
        """
        return self._store._goal_progress(self._scope.id, goal_id, valuer)
