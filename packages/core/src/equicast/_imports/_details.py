"""Looking up what the account does not know about the tickers an import adds."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from equicast._imports._types import PlannedPosition

_STAGE = "saving"


def _details_of(
    positions: Sequence[PlannedPosition],
    describe: Callable[[str], tuple[str, str, str, str] | None] | None,
    progress: Callable[[str, int, int], None] | None,
) -> dict[str, tuple[str, str, str, str]]:
    """Return ``(name, exchange, type, website)`` by ticker for the positions that are new.

    A ticker ``describe`` fails on or does not know is left out. ``progress("saving", done,
    total)`` is told after each lookup, and once at the start so the total is known.
    """
    wanted = [p for p in positions if not p.existing and describe is not None]
    if progress is not None:
        progress(_STAGE, 0, len(wanted))
    details: dict[str, tuple[str, str, str, str]] = {}
    for done, position in enumerate(wanted, start=1):
        try:
            found = describe(position.ticker) if describe is not None else None
        except Exception:
            found = None
        if found:
            details[position.ticker.upper()] = found
        if progress is not None:
            progress(_STAGE, done, len(wanted))
    return details
