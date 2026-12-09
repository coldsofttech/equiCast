"""Adding, listing, editing and deleting pies."""

from fastapi import HTTPException, status

from equicast_api._routers._v1._ids import AccountId, PieId
from equicast_api._routers._v1._users._accounts._pies._errors import (
    _ACCOUNT_ERRORS,
    _CREATE_ERRORS,
    _PIE_ERRORS,
)
from equicast_api._routers._v1._users._accounts._pies._responses import _response
from equicast_api._routers._v1._users._accounts._pies._router import _new_router
from equicast_api._schemas._v1 import PieCreate, PieResponse, PieUpdate
from equicast_api._sessions import CurrentSession

_router = _new_router()


@_router.get("", summary="List pies", responses=_ACCOUNT_ERRORS)
def list_pies(account_id: AccountId, session: CurrentSession) -> list[PieResponse]:
    """Return the account's pies, oldest first."""
    from equicast import UnknownAccountError

    try:
        return [_response(pie) for pie in session.pies.list(account_id)]
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@_router.post(
    "", summary="Add a pie", status_code=status.HTTP_201_CREATED, responses=_CREATE_ERRORS
)
def create_pie(account_id: AccountId, body: PieCreate, session: CurrentSession) -> PieResponse:
    """Add a pie to the account. Refused if the account already has a pie with this name."""
    from equicast import PieExistsError, UnknownAccountError

    try:
        pie = session.pies.add(account_id, body.name, body.description, body.icon)
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PieExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(pie)


@_router.patch(
    "/{pie_id}",
    summary="Edit a pie",
    responses={
        **_PIE_ERRORS,
        status.HTTP_409_CONFLICT: {"description": "The account already has a pie with this name."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid pie details."},
    },
)
def update_pie(
    account_id: AccountId, pie_id: PieId, body: PieUpdate, session: CurrentSession
) -> PieResponse:
    """Change a pie's name, description or icon; fields left out stay as they are."""
    from equicast import NotFoundError, PieExistsError

    changed = body.model_fields_set
    try:
        pie = session.pies.get(account_id, pie_id)
        name = body.name if "name" in changed and body.name is not None else pie.name
        description = (
            body.description
            if "description" in changed and body.description is not None
            else pie.description
        )
        icon = body.icon if "icon" in changed else pie.icon
        pie = session.pies.update(account_id, pie_id, name, description, icon)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PieExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(pie)


@_router.delete(
    "/{pie_id}",
    summary="Delete a pie",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **_PIE_ERRORS,
        status.HTTP_409_CONFLICT: {
            "description": "A holding in the pie still has a quantity; export it first."
        },
    },
)
def delete_pie(account_id: AccountId, pie_id: PieId, session: CurrentSession) -> None:
    """Delete a pie and its allocations. Refused while any of its holdings has a quantity."""
    from equicast import NotFoundError, PieNotEmptyError

    try:
        session.pies.delete(account_id, pie_id)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PieNotEmptyError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
