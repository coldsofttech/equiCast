"""The look-up-or-fetch steps the cached provider shares between its methods."""

from __future__ import annotations

from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast_market.cache._store import _DiskStore
    from equicast_market.config._settings import CacheTtls

_T = TypeVar("_T")

# Raise this when the cached values change shape, so entries from older versions are not reused.
_CACHE_VERSION = 13


def _key(kind: str, subject: str, *extra: object) -> tuple[object, ...]:
    """Return the cache key for one kind of answer about one symbol (or website)."""
    return (_CACHE_VERSION, kind, subject.strip().casefold(), *extra)


class _CachedLookups:
    """Answer from the store when a key is there; otherwise ask the vendor and keep the answer.

    ``kind`` names both the kind of answer and its time in ``CacheTtls``.
    """

    _cache: _DiskStore
    _ttls: CacheTtls

    def _lookup(self, kind: str, subject: str, fetch: Callable[[], _T | None]) -> _T | None:
        """Return one cached value, or fetch it; a value the vendor does not have is not kept."""
        key = _key(kind, subject)
        cached: _T | None = self._cache._get(key)
        if cached is not None:
            return cached
        found = fetch()
        if found is not None:
            self._cache._set(key, found, expire=getattr(self._ttls, kind))
        return found

    def _lookup_list(
        self,
        kind: str,
        subject: str,
        fetch: Callable[[], list[_T]],
        *extra: object,
        keep_empty: bool = False,
    ) -> list[_T]:
        """Return a cached list, or fetch it; an empty list is kept only if ``keep_empty``.

        ``extra`` is anything else the answer depends on, such as a search's limit.
        """
        key = _key(kind, subject, *extra)
        cached: tuple[_T, ...] | None = self._cache._get(key)
        if cached is not None:
            return list(cached)
        found = fetch()
        if found or keep_empty:
            self._cache._set(key, tuple(found), expire=getattr(self._ttls, kind))
        return found
