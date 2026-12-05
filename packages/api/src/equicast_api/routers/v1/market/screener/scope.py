"""The Screener scope: which securities get their website, growth and chart looked up.

Served under ``/api/v1/users/{user_id}/market/screener/scope``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from equicast.errors import UnknownUserError
from equicast_screener import ScreenerInputError
from fastapi import APIRouter, HTTPException, status

from equicast_api.config import SHUTDOWN_WAIT_SECONDS
from equicast_api.routers.v1.ids import UserId
from equicast_api.routers.v1.market.common import SEARCH_ERRORS, CurrentScope, Store, Sync
from equicast_api.routers.v1.users.users import Users
from equicast_api.schemas.v1 import (
    ScopeFieldResponse,
    ScopeImpactResponse,
    ScopeOptionsResponse,
    ScopeRequest,
    ScopeResponse,
    ScopeRuleModel,
    ScopeValueResponse,
)

if TYPE_CHECKING:
    from equicast_screener import Scope, ScreenerSync

router = APIRouter()

INVALID_SCOPE: dict[int | str, dict[str, Any]] = {
    status.HTTP_422_UNPROCESSABLE_CONTENT: SEARCH_ERRORS[422]
}


def _to_scope(body: ScopeRequest) -> Scope:
    from equicast_screener import Scope, ScopeRule

    rules = tuple(ScopeRule(rule.field, tuple(rule.values)) for rule in body.rules)
    return Scope(
        everything=body.everything,
        rules=rules,
        limit=body.limit,
        growth_years=body.growth_years,
    )


def _response(scope: Scope, *, saved: bool) -> ScopeResponse:
    rules = [ScopeRuleModel(field=rule.field, values=list(rule.values)) for rule in scope.rules]  # type: ignore[arg-type]
    return ScopeResponse(
        everything=scope.everything,
        rules=rules,
        limit=scope.limit,
        growth_years=scope.growth_years,
        saved=saved,
    )


def _look_up_now(sync: ScreenerSync) -> None:
    """Start the second step for the securities newly in scope.

    A refresh still on its first step reads the scope when it gets to the second, so it is left
    alone; one already on the second has its list, so it is stopped and started again.
    """
    current = sync.status()
    if current.state == "running":
        if current.phase == "prices":
            return
        sync.stop(wait=SHUTDOWN_WAIT_SECONDS)
    sync.start(lookups_only=True)


@router.get("/screener/scope", summary="Get the Screener scope")
def get_screener_scope(scope: CurrentScope, user_id: UserId, users: Users) -> ScopeResponse:
    """Return which securities get their website, growth and chart looked up.

    A user who has not chosen one gets the largest securities of their country.
    """
    return _response(scope, saved=users.scope(user_id) is not None)


@router.put(
    "/screener/scope",
    summary="Save the Screener scope",
    responses={**INVALID_SCOPE, status.HTTP_404_NOT_FOUND: {"description": "No such user."}},
)
def put_screener_scope(
    body: ScopeRequest, user_id: UserId, users: Users, store: Store, sync: Sync
) -> ScopeResponse:
    """Save the scope; if it adds securities or more years, start looking them up.

    Fewer years only trim the growth and chart already kept, and end a lookup still working
    on the longer period. Nothing else is ever deleted.
    """
    scope = _to_scope(body)
    try:
        impact = store.scope_impact(scope)
        before = users.scope(user_id)
        users.set_scope(user_id, scope)
        # A second step already running holds the old years, so it is stopped and begun again.
        retarget = (
            scope.growth_years != (before.growth_years if before else 1)
            and sync.status().state == "running"
            and sync.status().phase != "prices"
        )
        if retarget:
            sync.stop(wait=SHUTDOWN_WAIT_SECONDS)
        store.shorten_growth(scope.growth_years)
    except ScreenerInputError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="no such user") from exc
    if retarget:
        sync.start(lookups_only=True)
    elif impact.to_download:
        _look_up_now(sync)
    return _response(scope, saved=True)


@router.get("/screener/scope/options", summary="List what the scope rules can be set to")
def list_screener_scope_options(store: Store) -> ScopeOptionsResponse:
    """Return each field's values with how many securities have them, from the data kept here."""
    found = store.scope_options()
    fields = [
        ScopeFieldResponse(
            field=name,  # type: ignore[arg-type]
            values=[ScopeValueResponse(value=value, count=count) for value, count in values],
        )
        for name, values in found.fields.items()
    ]
    return ScopeOptionsResponse(total=found.total, details_ready=found.details_ready, fields=fields)


@router.post(
    "/screener/scope/preview", summary="Preview what a scope covers", responses=INVALID_SCOPE
)
def preview_screener_scope(body: ScopeRequest, store: Store, sync: Sync) -> ScopeImpactResponse:
    """Return how many securities a scope covers, how many are still to look up, and how long."""
    from equicast_screener.sync.settings import LOOKUPS_PER_SECOND

    try:
        impact = store.scope_impact(_to_scope(body))
    except ScreenerInputError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    speed = sync.lookup_speed() or LOOKUPS_PER_SECOND
    return ScopeImpactResponse(
        total=impact.total,
        in_scope=impact.in_scope,
        to_download=impact.to_download,
        seconds=round(impact.to_download / speed),
    )
