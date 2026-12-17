"""The one place a missing account, pie or holding becomes an HTTP error."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator


@contextmanager
def account_errors(
    *conflicts: type[Exception], invalid: bool = False, market: bool = False
) -> Iterator[None]:
    """Turn the library's account errors into HTTP errors.

    An unknown account, pie or holding is a 404. Each of ``conflicts`` is a 409. With
    ``invalid`` a ``ValueError`` is a 422, and with ``market`` a vendor failure is a 502.
    """
    from equicast import NotFoundError, UnknownAccountError
    from equicast.errors import MarketDataError
    from fastapi import HTTPException, status

    try:
        yield
    except (UnknownAccountError, NotFoundError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except conflicts as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except MarketDataError as exc:
        if not market:
            raise
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        if not invalid:
            raise
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
