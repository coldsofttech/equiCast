"""Committing a previewed import."""

from typing import Any

from fastapi import APIRouter, HTTPException, status

from equicast_api._routers._v1._market._common import Market
from equicast_api._routers._v1._users._accounts._imports._ids import _ImportId
from equicast_api._routers._v1._users._accounts._imports._progress import _forget, _reporter
from equicast_api._routers._v1._users._accounts._imports._responses import _invalid, _position
from equicast_api._schemas._v1 import ImportCommit, ImportCommitResponse
from equicast_api._sessions import CurrentSession

_router = APIRouter()

_COMMIT_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such import, or it has expired."},
    status.HTTP_409_CONFLICT: {"description": "The file was already imported into the account."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "description": "A chosen ticker is not in the file, or a pie is not the account's."
    },
}


@_router.post(
    "/imports/{import_id}/commit",
    summary="Commit an import",
    responses=_COMMIT_ERRORS,
)
def commit_import(
    import_id: _ImportId, body: ImportCommit, session: CurrentSession, market: Market
) -> ImportCommitResponse:
    """Write a previewed import: every instrument that has a symbol, or only the chosen ones.

    `mappings` sets the symbol of an instrument the preview could not match, or replaces one it
    suggested. An instrument still without a symbol is left out and listed in `unresolved`. The
    symbols used are remembered for the next import.

    `destinations` sends a symbol into one of the account's pies instead of the account: a symbol
    new to the pie starts at a 0% target (set targets before the pie is next saved), and the
    account's own holding is neither created nor changed. Each symbol goes to one place.

    A ticker the account does not hold yet is saved with the name, exchange and type the preview's
    lookup found; only one it found nothing for is asked of the market provider.

    Send a `progress_id` to read how far the commit is from the import progress endpoint: its
    stage is `saving`, with `done` of `total` new tickers looked up.
    """
    from equicast import DuplicateImportError, UnknownImportError

    def describe(ticker: str) -> tuple[str, str, str, str] | None:
        found = market.details(ticker)
        if found is None:
            return None
        return found.name, found.exchange, found.quote_type, found.website

    user_id, progress_id = session.user.id, body.progress_id
    try:
        result = session.imports.commit(
            import_id,
            body.tickers,
            describe,
            body.mappings,
            body.destinations,
            _reporter(user_id, progress_id) if progress_id else None,
        )
    except UnknownImportError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DuplicateImportError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    finally:
        if progress_id:
            _forget(user_id, progress_id)
    return ImportCommitResponse(
        positions=[_position(position) for position in result.positions],
        trades_added=result.trades_added,
        duplicates_skipped=result.duplicates_skipped,
        rejected=[_invalid(row) for row in result.rejected],
        unresolved=result.unresolved,
    )
