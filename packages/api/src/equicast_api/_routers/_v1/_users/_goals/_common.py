"""What the goal routes share: their router, errors and responses."""

from collections.abc import Generator
from contextlib import contextmanager
from typing import TYPE_CHECKING, Annotated, Any

from fastapi import APIRouter, HTTPException, Path, status

from equicast_api._schemas._v1._users._goals import GoalResponse, GoalSourceResponse

if TYPE_CHECKING:
    from equicast import GoalProgress, GoalSource, Session, Valuer

    from equicast_api._schemas._v1._users._goals import GoalSourceDetails

GoalId = Annotated[int, Path(ge=1, le=2**63 - 1, description="The goal's id.")]

_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such goal, account or pie."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid details."},
}


def _new_router() -> APIRouter:
    return APIRouter(prefix="/users/me/goals", tags=["goals"])


@contextmanager
def _mapped() -> Generator[None]:
    """Turn the library's goal errors into HTTP errors."""
    from equicast import NotFoundError, ValidationError

    try:
        yield
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


def _sources(items: list[GoalSourceDetails]) -> list[GoalSource]:
    from equicast import GoalSource

    return [GoalSource(**item.model_dump()) for item in items]


def _responses(session: Session, valuer: Valuer) -> list[GoalResponse]:
    """Describe every goal with its progress, in the user's order."""
    return _describe(session, valuer, session.goals.progress(valuer))


def _describe(session: Session, valuer: Valuer, found: list[GoalProgress]) -> list[GoalResponse]:
    """Describe the goals in ``found`` with the names of the accounts and pies behind them."""
    accounts: dict[int, str] = {}
    pies: dict[int, tuple[str, int]] = {}
    if any(item.contributions for item in found):
        for account in session.accounts.list():
            accounts[account.id] = account.name
            pies.update((p.id, (p.name, account.id)) for p in session.pies.list(account.id))
    return [_response(item, valuer.currency, accounts, pies) for item in found]


def _one(session: Session, valuer: Valuer, goal_id: int) -> GoalResponse:
    """Describe one goal with its progress; 404 if the user has no such goal."""
    with _mapped():
        progress = session.goals.progress_of(goal_id, valuer)
    return _describe(session, valuer, [progress])[0]


def _response(
    progress: GoalProgress,
    currency: str,
    accounts: dict[int, str],
    pies: dict[int, tuple[str, int]],
) -> GoalResponse:
    from dataclasses import asdict

    details = asdict(progress.goal)
    del details["sources"]
    sources = []
    for item in progress.contributions:
        source = item.source
        name, owner = "", None
        if source.pie_id is not None:
            name, owner = pies.get(source.pie_id, ("", None))
        elif source.account_id is not None:
            name = accounts.get(source.account_id, "")
        sources.append(
            GoalSourceResponse(
                **asdict(source),
                name=name,
                pie_account_id=owner,
                value=item.value,
                over_allocated=source in progress.over_allocated,
            )
        )
    return GoalResponse(
        **details,
        currency=currency,
        current_value=progress.current_value,
        percent=progress.percent,
        remaining=progress.remaining,
        over=progress.over,
        days_left=progress.days_left,
        unpriced_count=progress.unpriced_count,
        sources=sources,
    )
