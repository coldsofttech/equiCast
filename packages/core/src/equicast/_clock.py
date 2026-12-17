"""The one place the package asks what day it is, so it can be replaced when testing."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date


def _today() -> date:
    """Return today's date in the local time zone."""
    from datetime import date

    return date.today()
