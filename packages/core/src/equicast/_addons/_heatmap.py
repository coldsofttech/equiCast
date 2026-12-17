"""Gather what the ``heatmap`` add-on needs about each holding."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable


def heatmap_insights(
    symbols: Iterable[str],
    facts: Callable[[str], dict[str, str]],
    history: Callable[[str], Any],
    risk_level: Callable[[str], int | None],
) -> dict[str, Any] | None:
    """Return the Pro heatmap figures per symbol, or ``None`` without a licensed add-on.

    The ``heatmap`` add-on provides ``insights(symbols, facts, history, risk_level)``.
    ``facts`` gives a symbol's ``quote_type``, ``sector`` and ``industry``. A figure the vendor
    cannot answer for is left empty.
    """
    from equicast._addons._loader import _load_addons
    from equicast.errors import MarketDataError

    def known[T](ask: Callable[[str], T], empty: T) -> Callable[[str], T]:
        def answer(symbol: str) -> T:
            try:
                return ask(symbol)
            except MarketDataError, ValueError:
                return empty

        return answer

    no_facts: dict[str, str] = {}
    addon = _load_addons().get("heatmap")
    if addon is None:
        return None
    try:
        return dict(
            addon.insights(
                symbols,
                known(facts, no_facts),
                known(history, []),
                known(risk_level, None),
            )
        )
    except Exception:
        from equicast._logs import _logger

        _logger.debug("the heatmap add-on failed", exc_info=True)
        return None
