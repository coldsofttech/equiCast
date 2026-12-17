"""Queues what an account screen will need for its charts and risk rating."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends

from equicast_api._prefetch import Prefetch
from equicast_api._routers._v1._market._common import Guid, Market
from equicast_api._routers._v1._users._accounts._valuation import StoredValued


def _get_history_queue(
    prefetch: Prefetch, market: Market, guid: Guid, valuer: StoredValued
) -> Callable[[list[str]], None]:
    """Return a function that queues the history of symbols, and of the rates they need.

    Call it once the symbols are priced, so each one's currency is known. It never waits: the
    history is downloaded in the background and kept for whatever asks for it next.
    """
    from equicast.imports import split_currency

    def queue(symbols: list[str]) -> None:
        majors = {
            split_currency(quoted)[0] for s in symbols if (quoted := valuer.quoted_currency(s))
        }
        rates = [f"{m}{valuer.currency}=X" for m in sorted(majors) if m != valuer.currency]
        prefetch.request(guid, [*symbols, *rates], market.history)

    return queue


HistoryQueue = Annotated[Callable[[list[str]], None], Depends(_get_history_queue)]
