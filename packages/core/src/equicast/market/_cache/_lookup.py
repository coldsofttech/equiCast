"""The look-up-or-fetch steps the cached provider shares between its methods."""

from __future__ import annotations

from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market._cache._store import _DbStore
    from equicast.market._models import PriceBar
    from equicast.market._settings import CacheTtls

_T = TypeVar("_T")

# Raise this when the cached values change shape, so entries from older versions are not reused.
_CACHE_VERSION = 13


# The answers a currency pair (``EURGBP=X``) never has, so the vendor is not asked for them.
_NO_FX_ANSWER = frozenset(
    {"profile", "fundamentals", "news", "events", "dividends", "ex_dividend", "fund_holdings"}
)


class _Missing:
    """Kept in place of an answer the vendor does not have, so it is not asked again for a while."""


def _key(kind: str, subject: str, *extra: object) -> tuple[object, ...]:
    """Return the cache key for one kind of answer about one symbol (or website)."""
    return (_CACHE_VERSION, kind, subject.strip().casefold(), *extra)


def _is_fx(subject: str) -> bool:
    """Return whether the symbol is a currency pair such as ``EURGBP=X``."""
    return subject.strip().casefold().endswith("=x")


class _CachedLookups:
    """Answer from the store when a key is there; otherwise ask the vendor and keep the answer.

    ``kind`` names both the kind of answer and its time in ``CacheTtls``. An answer the vendor does
    not have is kept too, for ``CacheTtls.missing``, so a delisted symbol is not asked again soon.
    """

    _cache: _DbStore
    _ttls: CacheTtls

    def _lookup(self, kind: str, subject: str, fetch: Callable[[], _T | None]) -> _T | None:
        """Return one cached value, or fetch it; a value the vendor lacks is kept as missing."""
        if kind in _NO_FX_ANSWER and _is_fx(subject):
            return None
        key = _key(kind, subject)
        cached: object = self._cache._get(key)
        if isinstance(cached, _Missing):
            return None
        if cached is not None:
            return cached  # type: ignore[return-value]
        found = fetch()
        if found is not None:
            self._cache._set(key, found, expire=getattr(self._ttls, kind))
        else:
            self._cache._set(key, _Missing(), expire=self._ttls.missing)
        return found

    def _lookup_list(
        self,
        kind: str,
        subject: str,
        fetch: Callable[[], list[_T]],
        *extra: object,
        keep_empty: bool = False,
        keep: Callable[[list[_T]], bool] | None = None,
    ) -> list[_T]:
        """Return a cached list, or fetch it.

        A non-empty list is kept for the kind's time unless ``keep`` is given and refuses it, and an
        empty list is kept that long only if ``keep_empty``. Any other answer is kept for the
        shorter ``CacheTtls.missing`` time, so it is not asked for again at once.

        ``extra`` is anything else the answer depends on, such as a search's limit.
        """
        if kind in _NO_FX_ANSWER and _is_fx(subject):
            return []
        key = _key(kind, subject, *extra)
        cached: tuple[_T, ...] | None = self._cache._get(key)
        if cached is not None:
            return list(cached)
        found = fetch()
        kept = (found and (keep is None or keep(found))) or keep_empty
        expire = getattr(self._ttls, kind) if kept else self._ttls.missing
        self._cache._set(key, tuple(found), expire=expire)
        return found

    def _lookup_history(self, symbol: str, fetch: Callable[[], list[PriceBar]]) -> list[PriceBar]:
        """Return a symbol's cached daily history, or fetch it.

        A delisted symbol's last bars are kept only for the short ``CacheTtls.missing`` time, so
        they never pass for current prices for long, yet are not downloaded again on every request.
        """
        from equicast._clock import _today
        from equicast.holdings._delisting import _is_stale

        return self._lookup_list(
            "history",
            symbol,
            fetch,
            keep=lambda bars: not _is_stale(bars, _today()),
        )
