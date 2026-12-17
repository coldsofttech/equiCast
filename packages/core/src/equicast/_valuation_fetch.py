"""Looks up many prices for a valuation: one request per batch, or one per symbol."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    _Quote = tuple[float, str] | None


def _fetch_each(
    quote_of: Callable[[str], _Quote], symbols: list[str], workers: int, wait_seconds: float
) -> dict[str, _Quote]:
    """Look each symbol up on its own, side by side; one the vendor is slow to give is ``None``."""
    from concurrent.futures import ThreadPoolExecutor, wait

    pool = ThreadPoolExecutor(max_workers=min(workers, len(symbols)))
    futures = {symbol: pool.submit(quote_of, symbol) for symbol in symbols}
    wait(futures.values(), timeout=wait_seconds)
    pool.shutdown(wait=False)
    return {
        symbol: future.result() if future.done() and future.exception() is None else None
        for symbol, future in futures.items()
    }


def _fetch_batches(
    quotes_of: Callable[[list[str]], dict[str, _Quote]],
    symbols: list[str],
    size: int,
    workers: int,
    wait_seconds: float,
) -> dict[str, _Quote]:
    """Look the symbols up in batches of ``size``; one the vendor leaves out is ``None``."""
    from concurrent.futures import ThreadPoolExecutor, wait

    batches = [symbols[start : start + size] for start in range(0, len(symbols), size)]
    pool = ThreadPoolExecutor(max_workers=min(workers, len(batches)))
    futures = [(batch, pool.submit(quotes_of, batch)) for batch in batches]
    wait([future for _, future in futures], timeout=wait_seconds)
    pool.shutdown(wait=False)
    found: dict[str, _Quote] = {}
    for batch, future in futures:
        answer = future.result() if future.done() and future.exception() is None else {}
        found.update({symbol: answer.get(symbol) for symbol in batch})
    return found
