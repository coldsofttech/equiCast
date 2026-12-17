"""Previewing an import of a file, and previewing it again with other symbols."""

from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, HTTPException, Response, status

from equicast_api._routers._v1._ids import AccountId
from equicast_api._routers._v1._market._common import Market, Sync
from equicast_api._routers._v1._users._accounts._imports._ids import _ImportId
from equicast_api._routers._v1._users._accounts._imports._progress import _forget, _reporter
from equicast_api._routers._v1._users._accounts._imports._responses import _preview_response
from equicast_api._routers._v1._users._accounts._timing import _Timings
from equicast_api._schemas._v1 import ImportPreviewRequest, ImportPreviewResponse, ImportRemap
from equicast_api._sessions import CurrentSession

if TYPE_CHECKING:
    from equicast.market import Instrument

_router = APIRouter()

_PREVIEW_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
    status.HTTP_409_CONFLICT: {
        "description": "Every ticker of the file was already imported into the account."
    },
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "description": (
            "Unknown source, unreadable file, or a file of positions while your transaction type "
            "is per transaction."
        )
    },
}


@_router.post(
    "/accounts/{account_id}/imports",
    summary="Preview an import",
    responses=_PREVIEW_ERRORS,
)
def preview_import(
    account_id: AccountId,
    body: ImportPreviewRequest,
    session: CurrentSession,
    market: Market,
    sync: Sync,
    response: Response,
) -> ImportPreviewResponse:
    """Read a file and return what it would write. Nothing is saved until commit.

    Each ticker in the file is mapped to a market symbol: one you saved earlier, else one found by
    the ISIN, else a guess from the currency. `instruments` lists them with where each came from,
    so a wrong or missing one can be corrected at commit. Rows that are not trades are counted in
    `skipped`, and a split or similar on an imported instrument is in `corporate_actions`.

    A file you imported only in part can be previewed again: the tickers imported from it
    before are listed in `already_imported` and left out. It is refused (409) once every ticker
    in it has been imported.

    The `Server-Timing` header breaks the time into `read` (parsing and finding symbols) and
    `build`.

    A file of positions is refused (422) when your transaction type is per transaction. A file of
    trades is accepted in either; with average cost, `notes` says the trades are folded into one
    position per holding.

    A trades file is replayed by date: the positions are what the trades leave, `duplicates` are
    trades already imported, and a sell larger than the quantity held on its date is listed in
    `invalid_rows`.
    """
    from equicast import DuplicateImportError, UnknownAccountError

    def find(query: str) -> list[Instrument]:
        return market.quick_search(query, 5)

    def rate(currency: str, default: str) -> float | None:
        try:
            quote = market.quote(f"{currency}{default}=X")
        except Exception:
            return None
        return quote.price if quote and quote.price > 0 else None

    def rate_on(currency: str, default: str, day: str) -> float | None:
        try:
            bars = market.history(f"{currency}{default}=X")
        except Exception:
            return None
        earlier = [bar for bar in bars if bar.day.isoformat() <= day]
        # A trade older than the history gets the first rate.
        found = earlier[-1] if earlier else (bars[0] if bars else None)
        return found.close if found and found.close > 0 else None

    user_id, progress_id = session.user.id, body.progress_id
    timings = _Timings()
    sync.pause()  # the Screener waits while the file loads, and carries on right after
    try:
        with timings.measure("read"):
            preview = session.imports.preview(
                account_id,
                body.source,
                body.content.encode(),
                find,
                rate,
                rate_on,
                _reporter(user_id, progress_id) if progress_id else None,
            )
    except UnknownAccountError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except DuplicateImportError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    finally:
        sync.resume()
        if progress_id:
            _forget(user_id, progress_id)
    with timings.measure("build"):
        built = _preview_response(preview)
    timings.apply(response, "preview import")
    return built


@_router.post(
    "/imports/{import_id}/remap",
    summary="Preview an import again with other symbols",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No such import, or it has expired."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": (
                "A ticker is not in the file, a symbol is invalid or a pie is not the account's."
            )
        },
    },
)
def remap_import(
    import_id: _ImportId, body: ImportRemap, session: CurrentSession
) -> ImportPreviewResponse:
    """Work a previewed import out again with the symbols chosen so far. Nothing is saved.

    Send every symbol chosen, by the ticker as the file gives it; they apply over the suggestions
    of the first preview. The response is a preview with the same `import_id`, so the positions
    and trades match what a commit with the same `mappings` would write.
    """
    from equicast import UnknownImportError

    try:
        preview = session.imports.remap(import_id, body.mappings, body.destinations)
    except UnknownImportError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return _preview_response(preview)
