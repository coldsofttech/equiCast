"""Sign-in and account creation, served under ``/api/v1/auth``."""

import logging

from fastapi import APIRouter, HTTPException, status

from equicast_api.routers.v1.users import (
    REGISTER_ERRORS,
    UNAUTHORIZED,
    Users,
    picture_data_url,
    user_response,
)
from equicast_api.schemas.v1 import (
    AuthStatusResponse,
    Credentials,
    PasswordReset,
    ProfileTile,
    RecoveryCheck,
    RecoveryPromptResponse,
    RecoveryQuestionsResponse,
    Registration,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/status", summary="Does any account exist?")
def auth_status(users: Users) -> AuthStatusResponse:
    """Tell the sign-in screen which form to show first."""
    profiles = users.profiles()
    usernames = [username for username, _, _ in profiles]
    return AuthStatusResponse(
        registered=bool(usernames),
        usernames=usernames,
        profiles=[
            ProfileTile(username=username, picture=picture_data_url(picture, picture_type))
            for username, picture, picture_type in profiles
        ],
    )


@router.post(
    "/register",
    summary="Create an account",
    status_code=status.HTTP_201_CREATED,
    responses=REGISTER_ERRORS,
)
def register(body: Registration, users: Users) -> UserResponse:
    """Create an account, with its security answers when given. Refused if the username is taken."""
    from equicast import UserExistsError

    recovery = None
    if body.recovery is not None:
        recovery = [(choice.question, choice.answer) for choice in body.recovery]
    try:
        return user_response(users.register(body.username, body.password, recovery))
    except UserExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


logger = logging.getLogger("equicast.api")


@router.post("/login", summary="Sign in", responses=UNAUTHORIZED)
def login(body: Credentials, users: Users) -> UserResponse:
    """Check the username and password."""
    from equicast import InvalidCredentialsError

    try:
        return user_response(users.authenticate(body.username, body.password))
    except InvalidCredentialsError as exc:
        logger.warning("sign-in failed: wrong username or password")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.get("/recovery/questions", summary="List the security questions")
def recovery_questions(users: Users) -> RecoveryQuestionsResponse:
    """Return the 3 sets of security questions; an account picks one from each."""
    return RecoveryQuestionsResponse(
        sets=[list(questions) for questions in users.recovery_questions()]
    )


@router.get(
    "/recovery/{username}",
    summary="Get the security questions of an account",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No such user, or it has no security questions."}
    },
)
def recovery_prompt(username: str, users: Users) -> RecoveryPromptResponse:
    """Return the questions an account chose, so the forgotten password screen can ask them."""
    from equicast import RecoveryNotSetError, UnknownUserError

    try:
        return RecoveryPromptResponse(questions=users.recovery_questions_for(username))
    except (UnknownUserError, RecoveryNotSetError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/recovery/verify",
    summary="Check the security answers",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED,
        status.HTTP_404_NOT_FOUND: {
            "description": "No such user, or it has no security questions."
        },
        status.HTTP_429_TOO_MANY_REQUESTS: {"description": "Too many wrong answers."},
    },
)
def verify_recovery(body: RecoveryCheck, users: Users) -> None:
    """Check that every security answer matches, before asking for a new password."""
    from equicast import (
        InvalidCredentialsError,
        RecoveryNotSetError,
        TooManyAttemptsError,
        UnknownUserError,
    )

    try:
        users.verify_recovery(body.username, body.answers)
    except (UnknownUserError, RecoveryNotSetError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidCredentialsError as exc:
        logger.warning("password recovery failed: wrong security answers")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except TooManyAttemptsError as exc:
        logger.warning("password recovery locked: too many wrong answers")
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc


@router.post(
    "/recovery/reset",
    summary="Reset a forgotten password",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED,
        status.HTTP_404_NOT_FOUND: {
            "description": "No such user, or it has no security questions."
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "New password is too short or was used recently."
        },
        status.HTTP_429_TOO_MANY_REQUESTS: {"description": "Too many wrong answers."},
    },
)
def reset_password(body: PasswordReset, users: Users) -> None:
    """Replace a forgotten password once every security answer matches."""
    from equicast import (
        InvalidCredentialsError,
        RecoveryNotSetError,
        TooManyAttemptsError,
        UnknownUserError,
    )

    try:
        users.reset_password(body.username, body.answers, body.new_password)
    except (UnknownUserError, RecoveryNotSetError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidCredentialsError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except TooManyAttemptsError as exc:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
