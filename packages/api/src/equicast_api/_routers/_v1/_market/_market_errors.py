"""The one place market vendor failures become HTTP errors."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator


@contextmanager
def market_errors() -> Iterator[None]:
    """Turn a vendor failure into a 502 and an invalid request into a 422."""
    from equicast.errors import MarketDataError
    from fastapi import HTTPException, status

    try:
        yield
    except MarketDataError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
