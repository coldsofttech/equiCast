"""Listing, adding, editing and deleting goals, and setting what funds them."""

from typing import Annotated, Literal

from fastapi import Query

from equicast_api._routers._v1._users._accounts._valuation import Valued
from equicast_api._routers._v1._users._goals._common import (
    _ERRORS,
    GoalId,
    _mapped,
    _new_router,
    _one,
    _responses,
    _sources,
)
from equicast_api._schemas._v1._users._goals import (
    GoalChanges,
    GoalDetails,
    GoalPurpose,
    GoalResponse,
    GoalSources,
    GoalStatus,
)
from equicast_api._sessions import CurrentSession

_router = _new_router()
_Sort = Literal["position", "name", "target_amount", "target_date", "progress"]
_Id = Annotated[int | None, Query(ge=1, le=2**63 - 1)]


def _sorted(goals: list[GoalResponse], sort: str, order: str) -> list[GoalResponse]:
    keys = {
        "position": lambda goal: goal.position,
        "name": lambda goal: goal.name.casefold(),
        "target_amount": lambda goal: goal.target_amount,
        "target_date": lambda goal: goal.target_date,
        "progress": lambda goal: goal.percent,
    }
    # A goal without a target date comes last, whichever way the dates run.
    undated: list[GoalResponse] = []
    rest: list[GoalResponse] = []
    for goal in goals:
        (undated if sort == "target_date" and goal.target_date is None else rest).append(goal)
    return sorted(rest, key=keys[sort], reverse=order == "desc") + undated


@_router.get("", summary="List goals with their progress")
def list_goals(
    session: CurrentSession,
    valuer: Valued,
    status: GoalStatus | None = None,
    purpose: GoalPurpose | None = None,
    account_id: _Id = None,
    pie_id: _Id = None,
    sort: _Sort = "position",
    order: Literal["asc", "desc"] = "asc",
) -> list[GoalResponse]:
    """Return the goals and how far each has got.

    ``account_id`` or ``pie_id`` keeps the goals that one funds. An active goal found to have
    reached its target is recorded as achieved.
    """
    goals = [
        goal
        for goal in _responses(session, valuer)
        if (status is None or goal.status == status)
        and (purpose is None or goal.purpose == purpose)
        and (account_id is None or any(s.account_id == account_id for s in goal.sources))
        and (pie_id is None or any(s.pie_id == pie_id for s in goal.sources))
    ]
    return _sorted(goals, sort, order)


@_router.get("/{goal_id}", summary="Get a goal with its progress", responses=_ERRORS)
def get_goal(goal_id: GoalId, session: CurrentSession, valuer: Valued) -> GoalResponse:
    """Return one goal and how far it has got."""
    return _one(session, valuer, goal_id)


@_router.post("", summary="Add a goal", status_code=201, responses=_ERRORS)
def create_goal(body: GoalDetails, session: CurrentSession, valuer: Valued) -> GoalResponse:
    """Add a goal after the others, with what funds it."""
    with _mapped():
        goal = session.goals.add(
            body.name,
            body.purpose,
            body.target_amount,
            body.target_date.isoformat() if body.target_date else None,
            body.custom_purpose,
            body.description,
            _sources(body.sources),
            body.icon,
        )
    return _one(session, valuer, goal.id)


@_router.patch("/{goal_id}", summary="Edit a goal", responses=_ERRORS)
def update_goal(
    goal_id: GoalId, body: GoalChanges, session: CurrentSession, valuer: Valued
) -> GoalResponse:
    """Change a goal's details; fields left out stay as they are.

    A new target makes an achieved goal active again, to be judged against it.
    """
    with _mapped():
        current = session.goals.get(goal_id)
        target_date = current.target_date
        if "target_date" in body.model_fields_set:
            target_date = body.target_date.isoformat() if body.target_date else None
        session.goals.update(
            goal_id,
            current.name if body.name is None else body.name,
            current.purpose if body.purpose is None else body.purpose,
            current.target_amount if body.target_amount is None else body.target_amount,
            target_date,
            current.custom_purpose if body.custom_purpose is None else body.custom_purpose,
            current.description if body.description is None else body.description,
            body.icon if "icon" in body.model_fields_set else current.icon,
        )
    return _one(session, valuer, goal_id)


@_router.put("/{goal_id}/sources", summary="Set what funds a goal", responses=_ERRORS)
def set_goal_sources(
    goal_id: GoalId, body: GoalSources, session: CurrentSession, valuer: Valued
) -> GoalResponse:
    """Replace the accounts and pies that fund a goal.

    A pie cannot be given with its own account, which already includes it.
    """
    with _mapped():
        session.goals.set_sources(goal_id, _sources(body.sources))
    return _one(session, valuer, goal_id)


@_router.delete("/{goal_id}", summary="Delete a goal", status_code=204, responses=_ERRORS)
def delete_goal(goal_id: GoalId, session: CurrentSession) -> None:
    """Delete a goal. The accounts and pies that funded it are untouched."""
    with _mapped():
        session.goals.delete(goal_id)
