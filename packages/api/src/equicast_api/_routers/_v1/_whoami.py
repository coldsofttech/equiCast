"""Show the caller."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from equicast_api._auth import Principal, authenticate
from equicast_api._schemas._v1 import WhoAmIResponse

router = APIRouter()


@router.get(
    "/whoami",
    summary="Show the caller",
    responses={status.HTTP_401_UNAUTHORIZED: {"description": "Authentication failed."}},
)
def whoami(principal: Annotated[Principal, Depends(authenticate)]) -> WhoAmIResponse:
    """Return the authenticated caller. Protected unless authentication is switched off."""
    return WhoAmIResponse(subject=principal.subject, method=principal.method)
