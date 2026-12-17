"""The instrument, profile and icon tables, with how each answer is looked up or fetched."""

from __future__ import annotations

from typing import TYPE_CHECKING, TypeVar

from equicast.market._info._icons import _IconStore
from equicast.market._info._instruments import _InstrumentStore
from equicast.market._info._profiles import _ProfileStore

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market._db import _MarketDatabase
    from equicast.market._models import CompanyProfile, InstrumentDetails
    from equicast.market._settings import CacheTtls

_T = TypeVar("_T")


def _through(
    stored: tuple[_T | None, bool] | None,
    fetch: Callable[[], _T | None],
    keep: Callable[[_T | None], None],
    on_older: Callable[[], None] | None = None,
) -> _T | None:
    """Return a fresh stored answer; otherwise fetch and keep it.

    If the vendor cannot be reached, an older stored answer is better than none; ``on_older`` runs
    when it is used.

    Raises:
        MarketDataError: If the vendor cannot be reached and nothing is stored.
    """
    if stored is not None and stored[1]:
        return stored[0]
    from equicast.errors import MarketDataError

    try:
        found = fetch()
    except MarketDataError:
        if stored is not None and stored[0] is not None:
            from equicast.market._logs import _logger

            _logger.warning("the vendor could not be reached; using an older stored answer")
            if on_older is not None:
                on_older()
            return stored[0]
        raise
    keep(found)
    return found


class _InfoStore:
    """What the market database knows about the company behind each symbol."""

    def __init__(self, database: _MarketDatabase, ttls: CacheTtls) -> None:
        self._instruments = _InstrumentStore(database, ttls)
        self._profiles = _ProfileStore(database, ttls)
        self._icons = _IconStore(database, ttls)

    def _details(
        self, symbol: str, fetch: Callable[[], InstrumentDetails | None]
    ) -> InstrumentDetails | None:
        """Return the stored details of a symbol, or fetch them; ``None`` is not kept."""

        def keep(found: InstrumentDetails | None) -> None:
            if found is not None:
                self._instruments._put(symbol, found)

        return _through(self._instruments._get(symbol), fetch, keep)

    def _profile(
        self, symbol: str, fetch: Callable[[], CompanyProfile | None]
    ) -> CompanyProfile | None:
        """Return the stored profile of a symbol, or fetch it; ``None`` is not kept."""

        def keep(found: CompanyProfile | None) -> None:
            if found is not None:
                self._profiles._put(symbol, found)

        return _through(self._profiles._get(symbol), fetch, keep)

    def _icon(self, website: str, fetch: Callable[[], bytes | None]) -> bytes | None:
        """Return the icon of a website's domain, or fetch it.

        A domain with no icon is remembered for a day. If a refresh fails, the older icon is used
        and the next try is a day away, so a lasting outage is not asked about on every request.
        """
        from equicast.market._icons import domain_of

        domain = domain_of(website)
        if domain is None:
            return None
        stored = self._icons._get(domain)

        def retry_later() -> None:
            if stored is not None:
                self._icons._put(domain, stored[0], self._icons._ttls.icon_missing)

        return _through(stored, fetch, lambda image: self._icons._put(domain, image), retry_later)

    def _website(self, symbol: str) -> str:
        """Return the stored website of a symbol, fresh or not, or an empty string."""
        for kept in (self._instruments._get(symbol), self._profiles._get(symbol)):
            if kept is not None and kept[0].website:
                return kept[0].website
        return ""

    def _clear(self) -> None:
        """Forget every stored answer."""
        self._instruments._clear()
        self._profiles._clear()
        self._icons._clear()
