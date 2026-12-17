"""Looking the ISINs of a file up, many at once."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence

    from equicast.imports._ticker_mapping import ImportInstrument

_LOOKUP_WORKERS = 16  # cold, 16 took a 148-ticker file from ~6.5s to ~5s with no throttling; more
# gains little and risks the provider throttling the requests


class _Found(Protocol):
    """A search result that says more than its symbol."""

    @property
    def symbol(self) -> str: ...

    @property
    def name(self) -> str: ...

    @property
    def instrument_type(self) -> str: ...

    @property
    def exchange(self) -> str: ...


#: Looks symbols up for a query, best match first; it may raise when the vendor cannot be reached.
#: It is called from several threads at once.
type _Search = "Callable[[str], Sequence[str | _Found]]"


def _ask(search: _Search, isin: str) -> list[str | _Found]:
    try:
        return list(search(isin))
    except Exception:  # a failed lookup must never fail the import
        from equicast._logs import _logger

        _logger.debug("could not look up an ISIN", exc_info=True)
        return []


def _look_up(
    isins: Iterable[str],
    search: _Search | None,
    total: int,
    progress: Callable[[str, int, int], None] | None,
) -> dict[str, list[str | _Found]]:
    """Return what each ISIN finds.

    ``progress`` is told how many of the ``total`` tickers are done before each one; those with no
    lookup of their own count as done first.
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    found: dict[str, list[str | _Found]] = {}
    with ThreadPoolExecutor(max_workers=_LOOKUP_WORKERS) as pool:
        futures = (
            {pool.submit(_ask, search, isin): isin for isin in dict.fromkeys(isins)}
            if search is not None
            else {}
        )
        completions = as_completed(futures)
        try:
            for done in range(total):
                if progress is not None:
                    progress("tickers", done, total)
                if done >= total - len(futures):
                    future = next(completions)
                    found[futures[future]] = future.result()
        except BaseException:
            pool.shutdown(cancel_futures=True)
            raise
    return found


def _described(
    instruments: Iterable[ImportInstrument],
    describe: Callable[[str], tuple[str, str, str, str] | None] | None,
) -> Callable[[str], tuple[str, str, str, str] | None] | None:
    """Answer ``describe`` from what the preview's search said, asking it only for the rest."""
    if describe is None:
        return None
    known = {
        i.symbol.upper(): (i.name, i.exchange, i.instrument_type.replace(" ", "").upper(), "")
        for i in instruments
        if i.symbol and i.name
    }
    return lambda ticker: known.get(ticker.upper()) or describe(ticker)


def _by_symbol(found: Iterable[str | _Found]) -> dict[str, str | _Found]:
    """Key search results by symbol, keeping the first of each and their order."""
    named: dict[str, str | _Found] = {}
    for item in found:
        named.setdefault(item if isinstance(item, str) else item.symbol, item)
    return named
