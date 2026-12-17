"""Pricing an account's steps from the market database, for its value history."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast_api import _market_sync

if TYPE_CHECKING:
    from equicast import Valuer
    from equicast.pies import Priced, Step


def _stored_priced(
    valued: Valuer, steps: dict[str, list[Step]], interval: str | None
) -> tuple[dict[str, Priced], int]:
    """Return each symbol's stored closes and rates, and how many symbols could not be priced.

    Nothing is fetched here. A symbol with no stored price, bars or exchange rate is skipped and
    counted, and queued for the background sync, so a later request finds it.
    """
    from equicast.imports import split_currency
    from equicast.pies import Priced

    valued.warm(list(steps))
    parts: dict[str, tuple[str, float]] = {}
    for symbol in steps:
        quoted = valued.quoted_currency(symbol)
        if quoted is not None:
            parts[symbol] = split_currency(quoted)
    pairs = {
        f"{major}{valued.currency}=X" for major, _ in parts.values() if major != valued.currency
    }
    closes = _market_sync.stored_closes(list(parts), interval)
    rates = _market_sync.stored_closes(sorted(pairs))
    found: dict[str, Priced] = {}
    for symbol, (major, divisor) in parts.items():
        series = closes.get(symbol.upper())
        if series is None:
            continue
        if major == valued.currency:
            rate: tuple[list[str], list[float]] = ([], [])
        elif (stored := rates.get(f"{major}{valued.currency}=X".upper())) is not None:
            rate = stored
        else:
            continue
        found[symbol] = Priced(series[0], [c / divisor for c in series[1]], *rate)
    return found, len(steps) - len(found)
