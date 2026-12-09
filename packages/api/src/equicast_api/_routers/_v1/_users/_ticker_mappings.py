"""Ticker mappings, served under ``/api/v1/users/me/ticker-mappings``."""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import TickerMapper
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from equicast_api._routers._v1._ids import MappingId
from equicast_api._schemas._v1 import TickerMappingResponse, TickerMappingUpdate
from equicast_api._sessions import CurrentSession, Equi

if TYPE_CHECKING:
    from pathlib import Path

    from equicast.models import TickerMappingRow

router = APIRouter(prefix="/users/me/ticker-mappings", tags=["ticker-mappings"])

_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such mapping."}
}


@lru_cache
def _mapper_at(path: Path) -> TickerMapper:
    return TickerMapper(path)


def _get_ticker_mapper(equicast: Equi) -> TickerMapper:
    """Return the ticker mapper for the equiCast database in use."""
    return _mapper_at(equicast.path)


_Mapper = Annotated[TickerMapper, Depends(_get_ticker_mapper)]


def _response(row: TickerMappingRow) -> TickerMappingResponse:
    return TickerMappingResponse(
        id=row.id,
        source=row.source,
        source_ticker=row.source_ticker,
        isin=row.isin,
        symbol=row.symbol,
        exchange=row.exchange,
        currency=row.currency,
        updated_at=row.updated_at,
    )


@router.get("", summary="List ticker mappings")
def list_mappings(
    session: CurrentSession,
    mapper: _Mapper,
    q: Annotated[
        str,
        Query(max_length=40, description="Only mappings whose ticker, ISIN or symbol has this."),
    ] = "",
) -> list[TickerMappingResponse]:
    """Return the symbols you chose for a broker's tickers, so the next import reuses them."""
    return [_response(row) for row in mapper.mappings(session.user.id, q)]


@router.put(
    "/{mapping_id}",
    summary="Change a ticker mapping",
    responses={
        **_NOT_FOUND,
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid symbol."},
    },
)
def update_mapping(
    mapping_id: MappingId, body: TickerMappingUpdate, session: CurrentSession, mapper: _Mapper
) -> TickerMappingResponse:
    """Point the broker's ticker at another symbol. Holdings already imported are not changed."""
    from equicast import UnknownTickerMappingError, ValidationError

    try:
        row = mapper.update(session.user.id, mapping_id, body.symbol)
    except UnknownTickerMappingError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _response(row)


@router.delete(
    "/{mapping_id}",
    summary="Delete a ticker mapping",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_NOT_FOUND,
)
def delete_mapping(mapping_id: MappingId, session: CurrentSession, mapper: _Mapper) -> Response:
    """Forget the mapping. Holdings already imported are not changed."""
    from equicast import UnknownTickerMappingError

    try:
        mapper.delete(session.user.id, mapping_id)
    except UnknownTickerMappingError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
