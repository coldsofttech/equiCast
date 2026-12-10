"""Forgotten-password recovery by security questions, served under ``/api/v1/auth/recovery``."""

import logging

from fastapi import APIRouter, HTTPException, status

from equicast_api._routers._v1._users._common import UNAUTHORIZED
from equicast_api._schemas._v1 import (
    PasswordReset,
    RecoveryCheck,
    RecoveryPromptResponse,
    RecoveryQuestionsResponse,
)
from equicast_api._sessions import Equi, Registry

router = APIRouter(prefix="/recovery")
logger = logging.getLogger("equicast.api")

NOT_SET_UP = {"description": "No such user, or it has no security questions."}


@router.get("/questions", summary="List the security questions")
def recovery_questions(equicast: Equi) -> RecoveryQuestionsResponse:
    """Return the 3 sets of security questions; an account picks one from each."""
    return RecoveryQuestionsResponse(sets=[list(q) for q in equicast.recovery_questions()])


@router.get(
    "/{username}",
    summary="Get the security questions of an account",
    responses={status.HTTP_404_NOT_FOUND: NOT_SET_UP},
)
def recovery_prompt(username: str, equicast: Equi) -> RecoveryPromptResponse:
    """Return the questions an account chose, so the forgotten password screen can ask them."""
    from equicast import RecoveryNotSetError, UnknownUserError

    try:
        return RecoveryPromptResponse(questions=equicast.recovery_questions_for(username))
    except (UnknownUserError, RecoveryNotSetError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/verify",
    summary="Check the security answers",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED,
        status.HTTP_404_NOT_FOUND: NOT_SET_UP,
        status.HTTP_429_TOO_MANY_REQUESTS: {"description": "Too many wrong answers."},
    },
)
def verify_recovery(body: RecoveryCheck, equicast: Equi) -> None:
    """Check that every security answer matches, before asking for a new password."""
    from equicast import (
        InvalidCredentialsError,
        RecoveryNotSetError,
        TooManyAttemptsError,
        UnknownUserError,
    )

    try:
        equicast.verify_recovery(body.username, body.answers)
    except (UnknownUserError, RecoveryNotSetError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidCredentialsError as exc:
        logger.warning("password recovery failed: wrong security answers")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except TooManyAttemptsError as exc:
        logger.warning("password recovery locked: too many wrong answers")
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc


@router.post(
    "/reset",
    summary="Reset a forgotten password",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED,
        status.HTTP_404_NOT_FOUND: NOT_SET_UP,
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "New password is too short or was used recently."
        },
        status.HTTP_429_TOO_MANY_REQUESTS: {"description": "Too many wrong answers."},
    },
)
def reset_password(body: PasswordReset, equicast: Equi, registry: Registry) -> None:
    """Replace a forgotten password once every security answer matches.

    Every session of the account is signed out.
    """
    from equicast import (
        InvalidCredentialsError,
        RecoveryNotSetError,
        TooManyAttemptsError,
        UnknownUserError,
    )

    try:
        equicast.reset_password(body.username, body.answers, body.new_password)
    except (UnknownUserError, RecoveryNotSetError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidCredentialsError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except TooManyAttemptsError as exc:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    registry.drop_username(body.username)
