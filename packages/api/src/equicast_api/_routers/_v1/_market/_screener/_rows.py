"""Helpers that turn the Screener's query and rows into API values."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.screener import ScreenerRow

    from equicast_api._schemas._v1 import ScreenerRowResponse


def _symbol_list(value: str | None) -> tuple[str, ...] | None:
    """The comma-separated symbols as a tuple, or ``None`` when none were given."""
    found = tuple(part.strip() for part in (value or "").split(",") if part.strip())
    return found or None


def _row_response(row: ScreenerRow, in_scope: set[str] | None) -> ScreenerRowResponse:
    from equicast_api._routers._v1._market._common import icon_url
    from equicast_api._schemas._v1 import ScreenerRowResponse

    fields = {key: value for key, value in vars(row).items() if key != "website"}
    return ScreenerRowResponse(
        **fields,
        icon_url=icon_url(row.website),
        in_scope=in_scope is None or row.symbol in in_scope,
    )
