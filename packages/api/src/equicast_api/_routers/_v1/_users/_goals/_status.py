"""Ordering, archiving and reopening goals."""

from equicast_api._routers._v1._users._accounts._valuation import Valued
from equicast_api._routers._v1._users._goals._common import (
    _ERRORS,
    GoalId,
    _mapped,
    _new_router,
    _one,
    _responses,
)
from equicast_api._schemas._v1._users._goals import GoalOrder, GoalResponse
from equicast_api._sessions import CurrentSession

_router = _new_router()


@_router.put("/order", summary="Reorder goals", responses=_ERRORS)
def reorder_goals(body: GoalOrder, session: CurrentSession, valuer: Valued) -> list[GoalResponse]:
    """Place the goals in the order given, which must name each one once."""
    with _mapped():
        session.goals.reorder(body.ids)
    return _responses(session, valuer)


@_router.put("/{goal_id}/archive", summary="Archive a goal", responses=_ERRORS)
def archive_goal(goal_id: GoalId, session: CurrentSession, valuer: Valued) -> GoalResponse:
    """Put a goal away, keeping it."""
    with _mapped():
        session.goals.archive(goal_id)
    return _one(session, valuer, goal_id)


@_router.delete("/{goal_id}/archive", summary="Unarchive a goal", responses=_ERRORS)
def unarchive_goal(goal_id: GoalId, session: CurrentSession, valuer: Valued) -> GoalResponse:
    """Bring an archived goal back: achieved if it had been, otherwise active."""
    with _mapped():
        session.goals.unarchive(goal_id)
    return _one(session, valuer, goal_id)


@_router.post("/{goal_id}/reopen", summary="Reopen an achieved goal", responses=_ERRORS)
def reopen_goal(goal_id: GoalId, session: CurrentSession, valuer: Valued) -> GoalResponse:
    """Make an achieved goal active again.

    It is not marked achieved again until its value has dropped below the target and reached it
    once more, or the target changes.
    """
    with _mapped():
        session.goals.reopen(goal_id)
    return _one(session, valuer, goal_id)
