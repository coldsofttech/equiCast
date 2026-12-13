"""Dependencies that give a route the database, the sessions and the signed-in user."""

from functools import lru_cache
from typing import Annotated

from equicast import EquiCast, Session
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from equicast_api._config import get_settings
from equicast_api._sessions._registry import SessionRegistry

_bearer = HTTPBearer(auto_error=False, description="The token returned by `POST /auth/login`.")


@lru_cache
def get_equicast() -> EquiCast:
    """Return the equiCast database, opened once per process in the user's app data folder."""
    return EquiCast()


@lru_cache
def get_registry() -> SessionRegistry:
    """Return the signed-in sessions, created once per process."""
    return SessionRegistry(get_settings().session_idle_minutes * 60)


Equi = Annotated[EquiCast, Depends(get_equicast)]
Registry = Annotated[SessionRegistry, Depends(get_registry)]


def get_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> str:
    """Return the bearer token of the request, or refuse it with 401."""
    if credentials is None:
        raise _signed_out()
    return credentials.credentials


Token = Annotated[str, Depends(get_token)]


def get_session(token: Token, registry: Registry) -> Session:
    """Return the signed-in user's session, or refuse the request with 401."""
    session = registry.get(token)
    if session is None:
        raise _signed_out()
    return session


CurrentSession = Annotated[Session, Depends(get_session)]


def _signed_out() -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        detail="Sign in to continue.",
        headers={"WWW-Authenticate": "Bearer"},
    )
