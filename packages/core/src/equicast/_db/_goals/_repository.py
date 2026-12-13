"""Reads and writes of goals and their sources."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from equicast._db._database import Database
    from equicast._db._goals._rows import _GoalRow, _SourceRow


class _GoalRepository:
    """Store and look up a user's goals."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def _for_user(self, user_id: int) -> list[_GoalRow]:
        """Return the user's goals in their chosen order."""
        from sqlalchemy import select

        from equicast._db._goals._rows import _row
        from equicast._db.models import GoalSourceTable, GoalTable

        goals = (
            select(GoalTable)
            .where(GoalTable.user_id == user_id)
            .order_by(GoalTable.position, GoalTable.id)
        )
        sources = (
            select(GoalSourceTable)
            .join(GoalTable, GoalTable.id == GoalSourceTable.goal_id)
            .where(GoalTable.user_id == user_id)
            .order_by(GoalSourceTable.id)
        )
        with self._database.session() as session:
            found: dict[int, list[Any]] = {}
            for source in session.scalars(sources):
                found.setdefault(source.goal_id, []).append(source)
            return [_row(goal, found.get(goal.id, [])) for goal in session.scalars(goals)]

    def _add(self, user_id: int, values: dict[str, Any], sources: list[_SourceRow]) -> int:
        """Insert a goal after the user's others and return its id."""
        from sqlalchemy import func, select

        from equicast._db.models import GoalTable

        with self._database.session() as session:
            last = session.scalar(
                select(func.max(GoalTable.position)).where(GoalTable.user_id == user_id)
            )
            goal = GoalTable(user_id=user_id, position=0 if last is None else last + 1, **values)
            session.add(goal)
            session.flush()
            self._insert_sources(session, goal.id, sources)
            session.commit()
            return goal.id

    def _update(self, goal_id: int, values: dict[str, Any]) -> None:
        """Store new values for a goal."""
        from sqlalchemy import update

        from equicast._db.models import GoalTable

        with self._database.session() as session:
            session.execute(update(GoalTable).where(GoalTable.id == goal_id).values(**values))
            session.commit()

    def _replace_sources(self, goal_id: int, sources: list[_SourceRow], now: str) -> None:
        """Store the goal's sources as one set."""
        from sqlalchemy import delete, update

        from equicast._db.models import GoalSourceTable, GoalTable

        with self._database.session() as session:
            session.execute(delete(GoalSourceTable).where(GoalSourceTable.goal_id == goal_id))
            self._insert_sources(session, goal_id, sources)
            session.execute(update(GoalTable).where(GoalTable.id == goal_id).values(updated_at=now))
            session.commit()

    def _insert_sources(self, session: Session, goal_id: int, sources: list[_SourceRow]) -> None:
        from equicast._db.models import GoalSourceTable

        session.add_all(GoalSourceTable(goal_id=goal_id, **s._asdict()) for s in sources)

    def _delete(self, goal_id: int) -> None:
        """Remove a goal and its sources."""
        from sqlalchemy import delete

        from equicast._db.models import GoalSourceTable, GoalTable

        with self._database.session() as session:
            session.execute(delete(GoalSourceTable).where(GoalSourceTable.goal_id == goal_id))
            session.execute(delete(GoalTable).where(GoalTable.id == goal_id))
            session.commit()

    def _reorder(self, goal_ids: list[int]) -> None:
        """Place the goals in the order given."""
        from sqlalchemy import update

        from equicast._db.models import GoalTable

        with self._database.session() as session:
            for position, goal_id in enumerate(goal_ids):
                session.execute(
                    update(GoalTable).where(GoalTable.id == goal_id).values(position=position)
                )
            session.commit()
