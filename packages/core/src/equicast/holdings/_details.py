"""Filling in the name, type and website of holdings that were saved without them."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.holdings._store import _HoldingStore

type _Describe = "Callable[[str], tuple[str, str, str, str] | None]"


def _fill_details(store: _HoldingStore, user_id: int, account_id: int, describe: _Describe) -> int:
    """Look up each holding of the account that has no name, side by side, and save what is found.

    ``describe`` returns ``(name, exchange, instrument_type, website)``. A holding it fails on or
    does not know is left as it is, to be tried again later. Return how many were filled in.

    Raises:
        UnknownAccountError: If the user has no account with this id.
    """
    from concurrent.futures import ThreadPoolExecutor

    from equicast.imports._isin_lookup import _LOOKUP_WORKERS

    store._require_account(user_id, account_id)
    wanted = [row.ticker for row in store._holdings.for_account(account_id) if not row.name]
    if not wanted:
        return 0

    def ask(ticker: str) -> tuple[str, str, str, str] | None:
        try:
            return describe(ticker)
        except Exception:
            from equicast._logs import _logger

            _logger.debug("could not look up a holding's details", exc_info=True)
            return None

    with ThreadPoolExecutor(max_workers=min(_LOOKUP_WORKERS, len(wanted))) as pool:
        found = list(pool.map(ask, wanted))
    filled = 0
    for ticker, info in zip(wanted, found, strict=True):
        if info and info[0]:
            store._holdings.set_details(account_id, ticker, *info)
            filled += 1
    return filled
