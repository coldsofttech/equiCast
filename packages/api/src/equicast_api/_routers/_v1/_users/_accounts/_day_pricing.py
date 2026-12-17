"""Today's change from the live quotes, so it needs no price history per holding."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast import Valuer
    from equicast.pies import Priced, Step


def _day_priced(
    valued: Valuer,
    previous_of: Callable[[str], float | None],
    steps: dict[str, list[Step]],
) -> dict[str, Priced]:
    """Return each held symbol's previous close and latest price, in the user's currency.

    The previous close and its exchange rate come from the live quotes (``previous_of`` answers
    for a symbol, or for a rate such as ``USDGBP=X``), so the change since the previous close
    costs no history request. A symbol without a price, a previous close or a rate adds nothing.
    """
    from equicast.imports import split_currency
    from equicast.pies import Priced

    held = [symbol for symbol, history in steps.items() if history and history[-1].shares > 0]
    valued.warm(held)
    today = date.today()
    keys = [(today - timedelta(days=1)).isoformat(), today.isoformat()]
    found: dict[str, Priced] = {}
    for symbol in held:
        quoted = valued.quoted_currency(symbol)
        now = valued.price(symbol)
        previous = previous_of(symbol)
        if quoted is None or now is None or previous is None:
            continue
        major, divisor = split_currency(quoted)
        rate = 1.0 if major == valued.currency else previous_of(f"{major}{valued.currency}=X")
        if rate is None:
            continue
        found[symbol] = Priced(keys, [previous / divisor * rate, now], [], [])
    return found
