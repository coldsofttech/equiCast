"""Adds, changes, orders and removes a user's goals."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from equicast.goals._store._worth import _WorthPart

if TYPE_CHECKING:
    from collections.abc import Iterable
    from pathlib import Path

    from equicast._db._database import Database
    from equicast._db._goals._rows import _GoalRow, _SourceRow
    from equicast.models import Goal, GoalSource


def _now() -> str:
    from datetime import UTC, datetime

    return datetime.now(UTC).isoformat(timespec="seconds")


class _GoalsPart(_WorthPart):
    """Adds, changes, orders and removes goals."""

    def __init__(self, path: Path | Database | None = None) -> None:
        from equicast._db import Database
        from equicast._db._goals._repository import _GoalRepository

        database = Database.of(path)
        super().__init__(database)
        self._goals = _GoalRepository(database)

    def _all(self, user_id: int) -> list[Goal]:
        """Return the user's goals in their chosen order."""
        from equicast.goals._mapping import _goal_from_row

        return [_goal_from_row(row) for row in self._goals._for_user(user_id)]

    def _require(self, user_id: int, goal_id: int) -> _GoalRow:
        from equicast.errors import UnknownGoalError

        for row in self._goals._for_user(user_id):
            if row.id == goal_id:
                return row
        raise UnknownGoalError("goal not found")

    def _get(self, user_id: int, goal_id: int) -> Goal:
        """Return one goal.

        Raises:
            UnknownGoalError: If the user has no goal with this id.
        """
        from equicast.goals._mapping import _goal_from_row

        return _goal_from_row(self._require(user_id, goal_id))

    def _source_rows(self, user_id: int, sources: Iterable[GoalSource]) -> list[_SourceRow]:
        from equicast._db._goals._rows import _SourceRow
        from equicast.goals._validation import _validate_sources

        checked = _validate_sources(sources, *self._owned(user_id))
        return [
            _SourceRow(s.account_id, s.pie_id, s.share_type, float(s.share_value)) for s in checked
        ]

    def _create(
        self,
        user_id: int,
        name: str,
        purpose: str,
        target_amount: float,
        target_date: str | None = None,
        custom_purpose: str = "",
        description: str = "",
        sources: Iterable[GoalSource] = (),
        icon: str | None = None,
    ) -> Goal:
        """Add a goal after the user's others.

        Raises:
            ValidationError: If a detail or a source is invalid.
            UnknownAccountError: If the user has no account with a source's id.
            UnknownPieError: If the user has no pie with a source's id.
        """
        from equicast.goals._validation import _validate

        values = _validate(
            name, purpose, target_amount, target_date, custom_purpose, description, icon
        )
        rows = self._source_rows(user_id, sources)
        now = _now()
        goal_id = self._goals._add(user_id, {**values, "created_at": now, "updated_at": now}, rows)
        return self._get(user_id, goal_id)

    def _change(
        self,
        user_id: int,
        goal_id: int,
        name: str,
        purpose: str,
        target_amount: float,
        target_date: str | None = None,
        custom_purpose: str = "",
        description: str = "",
        icon: str | None = None,
    ) -> Goal:
        """Store new details. A new target reopens an achieved goal, to be judged afresh.

        Raises:
            ValidationError: If a detail is invalid.
            UnknownGoalError: If the user has no goal with this id.
        """
        from equicast.goals._validation import _validate

        values: dict[str, Any] = _validate(
            name, purpose, target_amount, target_date, custom_purpose, description, icon
        )
        row = self._require(user_id, goal_id)
        if values["target_amount"] != row.target_amount:
            values.update(held_open=False, achieved_at=None)
            if row.status == "achieved":
                values["status"] = "active"
        self._goals._update(goal_id, {**values, "updated_at": _now()})
        return self._get(user_id, goal_id)

    def _set_sources(self, user_id: int, goal_id: int, sources: Iterable[GoalSource]) -> Goal:
        """Replace what funds the goal.

        Raises:
            ValidationError: If a source is invalid.
            UnknownGoalError: If the user has no goal with this id.
            UnknownAccountError: If the user has no account with a source's id.
            UnknownPieError: If the user has no pie with a source's id.
        """
        self._require(user_id, goal_id)
        self._goals._replace_sources(goal_id, self._source_rows(user_id, sources), _now())
        return self._get(user_id, goal_id)

    def _remove(self, user_id: int, goal_id: int) -> None:
        """Delete a goal.

        Raises:
            UnknownGoalError: If the user has no goal with this id.
        """
        self._require(user_id, goal_id)
        self._goals._delete(goal_id)

    def _order(self, user_id: int, goal_ids: list[int]) -> list[Goal]:
        """Place the goals in the order given.

        Raises:
            ValidationError: If the ids are not exactly those of the user's goals.
        """
        from equicast.errors import ValidationError

        if sorted(goal_ids) != sorted(row.id for row in self._goals._for_user(user_id)):
            raise ValidationError("give every goal once")
        self._goals._reorder(goal_ids)
        return self._all(user_id)
