"""Sign-in and account creation, served under ``/api/v1/auth``."""

from fastapi import APIRouter, HTTPException, status

from equicast_api.routers.v1.users import REGISTER_ERRORS, UNAUTHORIZED, Users, user_response
from equicast_api.schemas.v1 import AuthStatusResponse, Credentials, UserResponse
from equicast import InvalidCredentialsError, UserExistsError

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/status", summary="Does any account exist?")
def auth_status(users: Users) -> AuthStatusResponse:
    """Tell the sign-in screen which form to show first."""
    usernames = users.usernames()
    return AuthStatusResponse(registered=bool(usernames), usernames=usernames)


@router.post(
    "/register",
    summary="Create an account",
    status_code=status.HTTP_201_CREATED,
    responses=REGISTER_ERRORS,
)
def register(body: Credentials, users: Users) -> UserResponse:
    """Create an account. Refused if the username is taken."""
    try:
        return user_response(users.register(body.username, body.password))
    except UserExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.post("/login", summary="Sign in", responses=UNAUTHORIZED)
def login(body: Credentials, users: Users) -> UserResponse:
    """Check the username and password."""
    try:
        return user_response(users.authenticate(body.username, body.password))
    except InvalidCredentialsError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
