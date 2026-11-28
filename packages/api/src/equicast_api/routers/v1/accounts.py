"""Sign-in and account creation, served under ``/api/v1/auth``."""

from functools import lru_cache
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status

from equicast_api.schemas import AuthStatusResponse, Credentials, UserResponse
from equicast import (
    InvalidCredentialsError,
    User,
    UserExistsError,
    UserStore,
)

router = APIRouter(prefix="/auth", tags=["auth"])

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


def _response(user: User) -> UserResponse:
    return UserResponse(id=user.id, username=user.username)


@router.get("/status", summary="Does any account exist?")
def auth_status(users: Users) -> AuthStatusResponse:
    """Tell the sign-in screen which form to show first."""
    return AuthStatusResponse(registered=users.has_users())


@router.post(
    "/register",
    summary="Create an account",
    status_code=status.HTTP_201_CREATED,
    responses=REGISTER_ERRORS,
)
def register(body: Credentials, users: Users) -> UserResponse:
    """Create an account. Refused if the username is taken."""
    try:
        return _response(users.register(body.username, body.password))
    except UserExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.post("/login", summary="Sign in", responses=UNAUTHORIZED)
def login(body: Credentials, users: Users) -> UserResponse:
    """Check the username and password."""
    try:
        return _response(users.authenticate(body.username, body.password))
    except InvalidCredentialsError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
