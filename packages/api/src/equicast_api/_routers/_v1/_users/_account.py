"""The signed-in user's password, security questions and account, under ``/api/v1/users/me``."""

from fastapi import APIRouter, HTTPException, status

from equicast_api._routers._v1._users._common import SIGNED_IN, UNAUTHORIZED
from equicast_api._schemas._v1 import (
    AccountDelete,
    PasswordChange,
    RecoveryStatusResponse,
    RecoveryUpdate,
)
from equicast_api._sessions import CurrentSession, Registry, Token

router = APIRouter(prefix="/users/me", tags=["users"])


@router.put(
    "/password",
    summary="Change the password",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED,
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "New password is too short or was used recently."
        },
    },
)
def change_password(
    body: PasswordChange, session: CurrentSession, token: Token, registry: Registry
) -> None:
    """Replace the password once the current one is confirmed.

    Every other session of the account is signed out; this one stays signed in.
    """
    from equicast import InvalidCredentialsError

    try:
        session.profile.change_password(body.current_password, body.new_password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    registry.drop_user(session.user.id, keep=token)


@router.get("/recovery", summary="Get the chosen security questions", responses=SIGNED_IN)
def get_recovery(session: CurrentSession) -> RecoveryStatusResponse:
    """Return which question the account picked in each set, or none if not set up yet."""
    return RecoveryStatusResponse(questions=session.profile.recovery_choices())


@router.put(
    "/recovery",
    summary="Set the security questions",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **SIGNED_IN,
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid questions or answers."},
    },
)
def set_recovery(body: RecoveryUpdate, session: CurrentSession) -> None:
    """Set or replace the security answers of the signed-in account."""
    try:
        session.profile.set_recovery([(choice.question, choice.answer) for choice in body.recovery])
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.delete("", summary="Delete the account", status_code=204, responses=UNAUTHORIZED)
def delete_account(body: AccountDelete, session: CurrentSession, registry: Registry) -> None:
    """Permanently remove the signed-in account once its password is confirmed.

    Every session of the account is signed out.
    """
    from equicast import InvalidCredentialsError

    from equicast_api._routers._v1._market._common import forget_user

    user_id = session.user.id
    guid = session.profile.guid()
    try:
        session.profile.delete(body.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    registry.drop_user(user_id)
    if guid is not None:
        forget_user(guid)
