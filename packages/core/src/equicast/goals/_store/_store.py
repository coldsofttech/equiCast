"""A user's goals, their status and how far they have got."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.goals._store._goals import _GoalsPart, _now

if TYPE_CHECKING:
    from equicast._valuation import Valuer
    from equicast.models import Goal, GoalProgress


class _GoalStore(_GoalsPart):
    """Manage a user's goals."""

    def _archive(self, user_id: int, goal_id: int) -> Goal:
        """Put a goal away, keeping it."""
        self._require(user_id, goal_id)
        self._goals._update(goal_id, {"status": "archived", "updated_at": _now()})
        return self._get(user_id, goal_id)

    def _unarchive(self, user_id: int, goal_id: int) -> Goal:
        """Bring an archived goal back: achieved if it had been, otherwise active."""
        row = self._require(user_id, goal_id)
        if row.status == "archived":
            status = "achieved" if row.achieved_at else "active"
            self._goals._update(goal_id, {"status": status, "updated_at": _now()})
        return self._get(user_id, goal_id)

    def _reopen(self, user_id: int, goal_id: int) -> Goal:
        """Make an achieved goal active again.

        It is not marked achieved again until its value has dropped below the target and
        reached it once more, or the target changes.

        Raises:
            ValidationError: If the goal is not achieved.
            UnknownGoalError: If the user has no goal with this id.
        """
        from equicast.errors import ValidationError

        if self._require(user_id, goal_id).status != "achieved":
            raise ValidationError("only an achieved goal can be reopened")
        changes = {"status": "active", "achieved_at": None, "held_open": True}
        self._goals._update(goal_id, {**changes, "updated_at": _now()})
        return self._get(user_id, goal_id)

    def _funding(
        self, user_id: int, account_id: int | None = None, pie_id: int | None = None
    ) -> list[Goal]:
        """Return the goals the account or pie funds directly."""
        return [
            goal
            for goal in self._all(user_id)
            if any((s.account_id, s.pie_id) == (account_id, pie_id) for s in goal.sources)
        ]

    def _all_progress(self, user_id: int, valuer: Valuer) -> list[GoalProgress]:
        """Return every goal's progress, marking the active ones that reached their target."""
        from datetime import date

        from equicast.goals._progress import _over_allocated, _progress

        goals = self._all(user_id)
        keys = {(s.account_id, s.pie_id) for goal in goals for s in goal.sources}
        worth = self._worth(user_id, keys, valuer)
        today = date.today()
        if self._mark(user_id, [_progress(goal, worth, set(), today) for goal in goals]):
            goals = self._all(user_id)
        over = _over_allocated(goals)
        return [_progress(goal, worth, over, today) for goal in goals]

    def _mark(self, user_id: int, progress: list[GoalProgress]) -> bool:
        """Record achievements and release reopened goals. Return whether a status changed."""
        held = {row.id for row in self._goals._for_user(user_id) if row.held_open}
        changed = False
        for item in progress:
            goal = item.goal
            if goal.status != "active":
                continue
            reached = item.current_value >= goal.target_amount
            if goal.id in held:
                if not reached:
                    self._goals._update(goal.id, {"held_open": False})
            elif reached:
                now = _now()
                self._goals._update(
                    goal.id, {"status": "achieved", "achieved_at": now, "updated_at": now}
                )
                changed = True
        return changed
