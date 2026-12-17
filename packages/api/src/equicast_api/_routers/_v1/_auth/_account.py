"""Sign-up, sign-in and sign-out, served under ``/api/v1/auth``."""

import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from equicast_api._routers._v1._users._common import (
    REGISTER_ERRORS,
    UNAUTHORIZED,
    picture_data_url,
    user_response,
)
from equicast_api._schemas._v1 import (
    AuthStatusResponse,
    Credentials,
    LoginResponse,
    ProfileTile,
    Registration,
    UserResponse,
)
from equicast_api._sessions import Equi, Registry, Token

router = APIRouter()
logger = logging.getLogger("equicast.api")


@router.get("/status", summary="Does any account exist?")
def auth_status(equicast: Equi) -> AuthStatusResponse:
    """Tell the sign-in screen which form to show first."""
    profiles = equicast.profiles()
    return AuthStatusResponse(
        registered=bool(profiles),
        usernames=[profile.username for profile in profiles],
        profiles=[
            ProfileTile(
                username=profile.username,
                picture=picture_data_url(profile.picture, profile.picture_type),
            )
            for profile in profiles
        ],
    )


@router.post(
    "/register",
    summary="Create an account",
    status_code=status.HTTP_201_CREATED,
    responses=REGISTER_ERRORS,
)
def register(body: Registration, equicast: Equi) -> UserResponse:
    """Create an account, with its security answers when given. Refused if the username is taken.

    It does not sign the account in; call `POST /auth/login` next.
    """
    from equicast import UserExistsError

    recovery = None
    if body.recovery is not None:
        recovery = [(choice.question, choice.answer) for choice in body.recovery]
    try:
        return user_response(equicast.register(body.username, body.password, recovery))
    except UserExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.post("/login", summary="Sign in", responses=UNAUTHORIZED)
def login(
    body: Credentials, equicast: Equi, registry: Registry, background: BackgroundTasks
) -> LoginResponse:
    """Check the username and password and return a token for the user routes.

    Signing in also gets the market data vendor ready in the background, so the first import is
    not slowed by its start-up.
    """
    from equicast import InvalidCredentialsError

    from equicast_api._routers._v1._market._warm import _warm_market

    try:
        session = equicast.login(body.username, body.password)
    except InvalidCredentialsError as exc:
        logger.warning("sign-in failed: wrong username or password")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    background.add_task(_warm_market)
    return LoginResponse(token=registry.open(session), user=user_response(session.user))


@router.post(
    "/logout",
    summary="Sign out",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={status.HTTP_401_UNAUTHORIZED: {"description": "No bearer token was sent."}},
)
def logout(token: Token, registry: Registry) -> None:
    """End the session of the token. Signing out twice, or with an expired token, is harmless."""
    registry.close(token)
