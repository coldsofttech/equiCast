"""Maps database rows to the goal models."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast._db._goals._rows import _GoalRow
    from equicast.models import Goal


def _goal_from_row(row: _GoalRow) -> Goal:
    from equicast.models import Goal, GoalSource

    values = row._asdict()
    del values["held_open"]
    values["sources"] = tuple(GoalSource(**source._asdict()) for source in row.sources)
    return Goal(**values)
