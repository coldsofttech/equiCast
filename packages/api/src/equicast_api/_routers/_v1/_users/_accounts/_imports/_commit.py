"""Committing a previewed import."""

from functools import cache
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, HTTPException, Response, status

from equicast_api._routers._v1._market._common import Market, Sync
from equicast_api._routers._v1._users._accounts._details import _vendor_describe
from equicast_api._routers._v1._users._accounts._imports._ids import _ImportId
from equicast_api._routers._v1._users._accounts._imports._progress import _forget, _reporter
from equicast_api._routers._v1._users._accounts._imports._responses import _invalid, _position
from equicast_api._routers._v1._users._accounts._timing import _Timings
from equicast_api._schemas._v1 import ImportCommit, ImportCommitResponse
from equicast_api._sessions import CurrentSession

if TYPE_CHECKING:
    from concurrent.futures import ThreadPoolExecutor

_router = APIRouter()

_COMMIT_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such import, or it has expired."},
    status.HTTP_409_CONFLICT: {"description": "The file was already imported into the account."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "description": "A chosen ticker is not in the file, or a pie is not the account's."
    },
}


@cache
def _pool() -> ThreadPoolExecutor:
    """Return the workers every commit shares, so each request does not start its own."""
    from concurrent.futures import ThreadPoolExecutor

    return ThreadPoolExecutor(max_workers=4, thread_name_prefix="import-commit")


@_router.post(
    "/imports/{import_id}/commit",
    summary="Commit an import",
    responses=_COMMIT_ERRORS,
)
def commit_import(
    import_id: _ImportId,
    body: ImportCommit,
    session: CurrentSession,
    market: Market,
    sync: Sync,
    response: Response,
) -> ImportCommitResponse:
    """Write a previewed import: every instrument that has a symbol, or only the chosen ones.

    `mappings` sets the symbol of an instrument the preview could not match, or replaces one it
    suggested. An instrument still without a symbol is left out and listed in `unresolved`. The
    symbols used are remembered for the next import.

    `destinations` sends a symbol into one of the account's pies instead of the account: a symbol
    new to the pie starts at a 0% target (set targets before the pie is next saved), and the
    account's own holding is neither created nor changed. Each symbol goes to one place.

    A ticker the account does not hold yet is saved with the name, exchange and type the preview's
    lookup found. The market is then asked, side by side with the delisting check, for the rest, so
    the commit waits for the slower of the two, not both. Whatever is still missing is filled in
    when the account is next opened.

    Send a `progress_id` to read how far the commit is from the import progress endpoint: its
    stage is `saving`, with `done` of `total` new tickers looked up.

    `delisted` lists imported tickers the market has no usable data for. They are kept and valued
    at cost. The `Server-Timing` header breaks the time into `save`, `names` and `delisting`.
    Tickers are priced with batched quotes, and only those left unpriced have their price
    history checked, which keeps a large commit fast.
    """
    from equicast import DuplicateImportError, UnknownImportError

    user_id, progress_id = session.user.id, body.progress_id
    timings = _Timings()
    sync.pause()  # the Screener waits while the import is saved, and carries on right after
    try:
        with timings.measure("save"):
            result = session.imports.commit(
                import_id,
                body.tickers,
                lambda _ticker: (
                    None
                ),  # only what the preview found now; the rest is filled in below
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
        sync.resume()
        if progress_id:
            _forget(user_id, progress_id)
    held = [p.ticker.upper() for p in result.positions if not p.pie_id]
    from equicast_api._market_sync import request_market_sync

    request_market_sync([p.ticker for p in result.positions])
    market.remember_isins(result.matched)  # the file's ISINs, which the vendor often lacks

    def name_holdings() -> None:
        with timings.measure("names"):
            session.holdings.fill_details(result.account_id, _vendor_describe(market))

    def check_delisting() -> list[str]:
        with timings.measure("delisting"):
            return session.holdings.refresh_delisted(
                result.account_id, market.history, held, market.snapshots
            )

    pool = _pool()
    naming = pool.submit(name_holdings)
    delisted = pool.submit(check_delisting).result()
    naming.result()
    timings.apply(response, "commit import")
    return ImportCommitResponse(
        positions=[_position(position) for position in result.positions],
        trades_added=result.trades_added,
        duplicates_skipped=result.duplicates_skipped,
        rejected=[_invalid(row) for row in result.rejected],
        unresolved=result.unresolved,
        delisted=[ticker for ticker in held if ticker in delisted],
    )
