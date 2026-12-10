"""What the watchlist routes share: their router, errors and responses."""

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import asdict
from typing import TYPE_CHECKING, Annotated, Any

from fastapi import APIRouter, HTTPException, Path, status

from equicast_api._schemas._v1._users._watchlists import WatchlistResponse

if TYPE_CHECKING:
    from equicast.models import Watchlist

WatchlistId = Annotated[int, Path(ge=1, description="The watchlist's id.")]

_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such watchlist or symbol."},
    status.HTTP_409_CONFLICT: {"description": "The request clashes with what is stored."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid details."},
}


def _new_router() -> APIRouter:
    return APIRouter(prefix="/users/me/watchlists", tags=["watchlists"])


@contextmanager
def _mapped() -> Generator[None]:
    """Turn the library's watchlist errors into HTTP errors."""
    from equicast import (
        AlreadyExistsError,
        NotFoundError,
        ValidationError,
        WatchlistDefaultError,
        WatchlistPinLimitError,
    )

    try:
        yield
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (AlreadyExistsError, WatchlistDefaultError, WatchlistPinLimitError) as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


def _response(watchlist: Watchlist) -> WatchlistResponse:
    return WatchlistResponse(**asdict(watchlist))
