"""Listing the imports that were confirmed, and what each one wrote."""

from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Query, status

from equicast_api._routers._v1._users._accounts._imports._ids import _RunId
from equicast_api._schemas._v1 import (
    ImportRunHoldingResponse,
    ImportRunPage,
    ImportRunResponse,
    ImportRunTradeResponse,
)
from equicast_api._sessions import CurrentSession

_router = APIRouter()

_RUN_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such import."},
}


@_router.get("/import-runs", summary="List confirmed imports")
def list_import_runs(
    session: CurrentSession,
    sort: Annotated[
        str,
        Query(
            pattern="^(created_at|account_id|holdings_count|trades_count|total_value)$",
            description="The column to sort by.",
        ),
    ] = "created_at",
    descending: Annotated[bool, Query(description="Sort the largest or newest first.")] = True,
    limit: Annotated[int, Query(ge=1, le=100, description="How many imports to return.")] = 20,
    offset: Annotated[int, Query(ge=0, description="How many imports to skip.")] = 0,
) -> ImportRunPage:
    """List the imports you confirmed, newest first unless sorted otherwise, a page at a time."""
    items, total = session.imports.runs(sort, descending, limit, offset)
    return ImportRunPage(items=[ImportRunResponse(**item) for item in items], total=total)  # type: ignore[arg-type]


@_router.get(
    "/import-runs/{run_id}/holdings",
    summary="List the holdings of an import",
    responses=_RUN_ERRORS,
)
def list_import_run_holdings(
    run_id: _RunId, session: CurrentSession
) -> list[ImportRunHoldingResponse]:
    """List the holdings an import left, as they were when it was confirmed."""
    from equicast import UnknownImportError

    try:
        found = session.imports.run_holdings(run_id)
    except UnknownImportError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return [ImportRunHoldingResponse(**item) for item in found]  # type: ignore[arg-type]


@_router.get(
    "/import-runs/{run_id}/trades",
    summary="List the trades of an import",
    responses=_RUN_ERRORS,
)
def list_import_run_trades(run_id: _RunId, session: CurrentSession) -> list[ImportRunTradeResponse]:
    """List the trades an import added, oldest first."""
    from equicast import UnknownImportError

    try:
        found = session.imports.run_trades(run_id)
    except UnknownImportError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return [ImportRunTradeResponse(**item) for item in found]  # type: ignore[arg-type]
