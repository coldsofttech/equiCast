"""Pies kept in an account, served under
``/api/v1/users/{user_id}/accounts/{account_id}/pies``."""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import PieStore
from fastapi import APIRouter, Depends, HTTPException, status

from equicast_api.routers.v1.ids import AccountId, UserId
from equicast_api.schemas.v1 import PieCreate, PieResponse

if TYPE_CHECKING:
    from equicast import Pie

router = APIRouter(prefix="/users/{user_id}/accounts/{account_id}/pies", tags=["pies"])

ACCOUNT_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
}
CREATE_ERRORS: dict[int | str, dict[str, Any]] = {
    **ACCOUNT_ERRORS,
    status.HTTP_409_CONFLICT: {"description": "The account already has a pie with this name."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid pie details."},
}


@lru_cache
def get_pie_store() -> PieStore:
    """Return the pie store, created once per process in the user's app data folder."""
    return PieStore()


Pies = Annotated[PieStore, Depends(get_pie_store)]


def _response(pie: Pie) -> PieResponse:
    return PieResponse(id=pie.id, name=pie.name, description=pie.description, icon=pie.icon)


@router.get("", summary="List pies", responses=ACCOUNT_ERRORS)
def list_pies(user_id: UserId, account_id: AccountId, pies: Pies) -> list[PieResponse]:
    """Return the account's pies, oldest first."""
    from equicast import UnknownAccountError

    try:
        return [_response(pie) for pie in pies.for_account(user_id, account_id)]
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("", summary="Add a pie", status_code=status.HTTP_201_CREATED, responses=CREATE_ERRORS)
def create_pie(user_id: UserId, account_id: AccountId, body: PieCreate, pies: Pies) -> PieResponse:
    """Add a pie to the account. Refused if the account already has a pie with this name."""
    from equicast import PieExistsError, UnknownAccountError

    try:
        pie = pies.add(user_id, account_id, body.name, body.description, body.icon)
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except PieExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(pie)
