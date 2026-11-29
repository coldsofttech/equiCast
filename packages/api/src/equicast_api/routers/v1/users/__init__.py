"""User profiles, settings and account deletion, served under ``/api/v1/users``."""

import base64
import binascii
from functools import lru_cache
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status

from equicast_api.schemas.v1 import (
    AccountDelete,
    PasswordChange,
    ProfileUpdate,
    SettingsUpdate,
    UserResponse,
)
from equicast import (
    GeneralSettings,
    MarketSettings,
    SettingsStore,
    InvalidCredentialsError,
    UnknownUserError,
    User,
    UserExistsError,
    UserStore,
)

router = APIRouter(prefix="/users", tags=["users"])

UNAUTHORIZED: dict[int | str, dict[str, Any]] = {
    status.HTTP_401_UNAUTHORIZED: {"description": "Invalid username or password."}
}
REGISTER_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_409_CONFLICT: {"description": "Username is already taken."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid username or password."},
}


@lru_cache
def get_user_store() -> UserStore:
    """Return the user store, created once per process in the user's app data folder."""
    return UserStore()


Users = Annotated[UserStore, Depends(get_user_store)]


@lru_cache
def get_settings_store() -> SettingsStore:
    """Return the settings store, created once per process in the user's app data folder."""
    return SettingsStore()


Settings = Annotated[SettingsStore, Depends(get_settings_store)]


def user_response(user: User) -> UserResponse:
    picture = None
    if user.picture is not None:
        encoded = base64.b64encode(user.picture).decode("ascii")
        picture = f"data:{user.picture_type};base64,{encoded}"
    return UserResponse(
        id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        picture=picture,
        currency=user.currency,
        transaction_type=user.transaction_type,
        tax_residency=user.tax_residency,
        income_tax_band=user.income_tax_band,
        news_days=user.news_days,
        market_provider=user.market_provider,
        live_refresh_minutes=user.live_refresh_minutes,
        default_period=user.default_period,
    )


def _decode_picture(data_url: str | None) -> tuple[bytes | None, str | None]:
    if data_url is None:
        return None, None
    header, _, payload = data_url.partition(",")
    if not header.startswith("data:") or not header.endswith(";base64"):
        raise ValueError("picture must be a base64 data URL")
    try:
        return base64.b64decode(payload, validate=True), header[5:-7]
    except binascii.Error:
        raise ValueError("picture is not valid base64") from None


@router.put(
    "/{user_id}/profile",
    summary="Update a profile",
    responses={
        **REGISTER_ERRORS,
        status.HTTP_404_NOT_FOUND: {"description": "No such user."},
    },
)
def update_profile(user_id: int, body: ProfileUpdate, users: Users) -> UserResponse:
    """Change the names, username and picture of an account."""
    try:
        picture, picture_type = _decode_picture(body.picture)
        user = users.update_profile(
            user_id, body.username, body.first_name, body.last_name, picture, picture_type
        )
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except UserExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return user_response(user)


@router.put(
    "/{user_id}/settings",
    summary="Update settings",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No such user."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Unsupported choice."},
    },
)
def update_settings(user_id: int, body: SettingsUpdate, settings: Settings) -> UserResponse:
    """Change the currency, transaction type and tax details of an account."""
    try:
        user = settings.update(
            user_id,
            GeneralSettings(
                body.currency, body.transaction_type, body.tax_residency, body.income_tax_band
            ),
            MarketSettings(
                body.market_provider,
                body.news_days,
                body.default_period,
                body.live_refresh_minutes,
            ),
        )
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return user_response(user)


@router.put(
    "/{user_id}/password",
    summary="Change the password",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED,
        status.HTTP_404_NOT_FOUND: {"description": "No such user."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "New password is too short or was used recently."},
    },
)
def change_password(user_id: int, body: PasswordChange, users: Users) -> None:
    """Replace the password of an account once its current password is confirmed."""
    try:
        users.change_password(user_id, body.current_password, body.new_password)
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidCredentialsError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.delete(
    "/{user_id}",
    summary="Delete an account",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED,
        status.HTTP_404_NOT_FOUND: {"description": "No such user."},
    },
)
def delete_account(user_id: int, body: AccountDelete, users: Users) -> None:
    """Permanently remove an account once its password is confirmed."""
    try:
        users.delete_account(user_id, body.password)
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidCredentialsError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
