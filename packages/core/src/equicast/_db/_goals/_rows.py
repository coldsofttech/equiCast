"""The rows the goal repository hands back."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from equicast._db.models import GoalSourceTable, GoalTable


class _SourceRow(NamedTuple):
    """A ``goal_sources`` row, without its ids of no use outside the table."""

    account_id: int | None
    pie_id: int | None
    share_type: str
    share_value: float


class _GoalRow(NamedTuple):
    """A ``goals`` row with its sources."""

    id: int
    name: str
    purpose: str
    custom_purpose: str
    description: str
    icon: str | None
    target_amount: float
    target_date: str | None
    status: str
    achieved_at: str | None
    held_open: bool
    position: int
    created_at: str
    updated_at: str
    sources: tuple[_SourceRow, ...]


def _row(goal: GoalTable, sources: list[GoalSourceTable]) -> _GoalRow:
    values = {name: getattr(goal, name) for name in _GoalRow._fields if name != "sources"}
    return _GoalRow(
        **values,
        sources=tuple(
            _SourceRow(s.account_id, s.pie_id, s.share_type, s.share_value) for s in sources
        ),
    )
