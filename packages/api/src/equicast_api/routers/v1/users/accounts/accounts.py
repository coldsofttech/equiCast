"""Investment accounts (ISA, GIA and so on), served under ``/api/v1/users/{user_id}/accounts``."""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import AccountStore
from fastapi import APIRouter, Depends, HTTPException, status

from equicast_api.routers.v1.ids import AccountId, UserId
from equicast_api.schemas.v1 import AccountCreate, AccountResponse

if TYPE_CHECKING:
    from equicast import Account

router = APIRouter(prefix="/users/{user_id}/accounts", tags=["accounts"])

CREATE_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such user."},
    status.HTTP_409_CONFLICT: {"description": "The user already has an account with this name."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid account details."},
}

ACCOUNT_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
}
UPDATE_ERRORS: dict[int | str, dict[str, Any]] = {
    **ACCOUNT_ERRORS,
    status.HTTP_409_CONFLICT: {"description": "The user already has an account with this name."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid account details."},
}


@lru_cache
def get_account_store() -> AccountStore:
    """Return the account store, created once per process in the user's app data folder."""
    return AccountStore()


Accounts = Annotated[AccountStore, Depends(get_account_store)]


def _response(account: Account) -> AccountResponse:
    return AccountResponse(
        id=account.id,
        name=account.name,
        description=account.description,
        account_type=account.account_type,
        vendor=account.vendor,
        icon=account.icon,
    )


@router.get("", summary="List accounts")
def list_accounts(user_id: UserId, accounts: Accounts) -> list[AccountResponse]:
    """Return the user's accounts, oldest first."""
    return [_response(account) for account in accounts.for_user(user_id)]


@router.post(
    "",
    summary="Create an account",
    status_code=status.HTTP_201_CREATED,
    responses=CREATE_ERRORS,
)
def create_account(user_id: UserId, body: AccountCreate, accounts: Accounts) -> AccountResponse:
    """Add an account. Refused if the user already has one with this name."""
    from equicast import AccountExistsError, UnknownUserError

    try:
        account = accounts.create(
            user_id, body.name, body.account_type, body.description, body.vendor, body.icon
        )
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AccountExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(account)


@router.get("/{account_id}", summary="Get an account", responses=ACCOUNT_ERRORS)
def get_account(user_id: UserId, account_id: AccountId, accounts: Accounts) -> AccountResponse:
    """Return one of the user's accounts."""
    from equicast import UnknownAccountError

    try:
        return _response(accounts.get(user_id, account_id))
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.put("/{account_id}", summary="Change an account", responses=UPDATE_ERRORS)
def update_account(
    user_id: UserId, account_id: AccountId, body: AccountCreate, accounts: Accounts
) -> AccountResponse:
    """Replace an account's details. Refused if another account already has the name."""
    from equicast import AccountExistsError, UnknownAccountError

    try:
        account = accounts.update(
            user_id,
            account_id,
            body.name,
            body.account_type,
            body.description,
            body.vendor,
            body.icon,
        )
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AccountExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(account)


@router.delete(
    "/{account_id}",
    summary="Delete an account",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=ACCOUNT_ERRORS,
)
def delete_account(user_id: UserId, account_id: AccountId, accounts: Accounts) -> None:
    """Permanently remove an account."""
    from equicast import UnknownAccountError

    try:
        accounts.delete(user_id, account_id)
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
