"""Removes goals and their sources as part of removing a user, account or pie."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def _delete_for_user(session: Session, user_id: int) -> None:
    """Remove every goal of the user, with its sources. The caller commits."""
    from sqlalchemy import delete, select

    from equicast._db.models import GoalSourceTable, GoalTable

    owned = select(GoalTable.id).where(GoalTable.user_id == user_id)
    session.execute(delete(GoalSourceTable).where(GoalSourceTable.goal_id.in_(owned)))
    session.execute(delete(GoalTable).where(GoalTable.user_id == user_id))


def _delete_for_pie(session: Session, pie_id: int) -> None:
    """Stop the pie funding any goal. The caller commits."""
    from sqlalchemy import delete

    from equicast._db.models import GoalSourceTable

    session.execute(delete(GoalSourceTable).where(GoalSourceTable.pie_id == pie_id))


def _delete_for_account(session: Session, account_id: int) -> None:
    """Stop the account and its pies funding any goal.

    Call it before the pies are removed. The caller commits.
    """
    from sqlalchemy import delete, or_, select

    from equicast._db.models import GoalSourceTable, PieTable

    pies = select(PieTable.id).where(PieTable.account_id == account_id)
    session.execute(
        delete(GoalSourceTable).where(
            or_(GoalSourceTable.account_id == account_id, GoalSourceTable.pie_id.in_(pies))
        )
    )
