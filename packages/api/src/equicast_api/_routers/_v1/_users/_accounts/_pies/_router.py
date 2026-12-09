"""The router each pie module registers its routes on."""

from fastapi import APIRouter


def _new_router() -> APIRouter:
    return APIRouter(prefix="/users/me/accounts/{account_id}/pies", tags=["pies"])
