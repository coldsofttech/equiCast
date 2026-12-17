from typing import Any

from equicast.market._cache._lookup import _CACHE_VERSION, _CachedLookups, _key
from equicast.market._settings import CacheTtls


class MemoryStore:
    def __init__(self) -> None:
        self.values: dict[object, Any] = {}
        self.expiries: list[float | None] = []

    def _get(self, key: object) -> Any:
        return self.values.get(key)

    def _set(self, key: object, value: object, expire: float | None = None) -> None:
        self.values[key] = value
        self.expiries.append(expire)


def _lookups() -> tuple[_CachedLookups, MemoryStore]:
    lookups, store = _CachedLookups(), MemoryStore()
    lookups._cache = store  # type: ignore[assignment]
    lookups._ttls = CacheTtls(details=7, search=9)
    return lookups, store


def test_key_holds_the_version_kind_normalised_subject_and_extras() -> None:
    assert _key("search", "  AaPl ", 5) == (_CACHE_VERSION, "search", "aapl", 5)


def test_lookup_keeps_a_value_for_its_ttl_and_fetches_once() -> None:
    lookups, store = _lookups()
    assert lookups._lookup("details", "A", lambda: "first") == "first"
    assert lookups._lookup("details", "a", lambda: "second") == "first"
    assert store.expiries == [7]


def test_lookup_remembers_a_missing_value_for_a_short_while() -> None:
    lookups, store = _lookups()
    assert lookups._lookup("details", "A", lambda: None) is None
    assert lookups._lookup("details", "A", lambda: "later") is None
    assert store.expiries == [CacheTtls().missing]


def test_lookup_skips_the_vendor_for_what_a_currency_pair_never_has() -> None:
    lookups, store = _lookups()
    calls: list[str] = []

    def fetch() -> None:
        calls.append("asked")

    assert lookups._lookup("fundamentals", "EURGBP=X", fetch) is None
    assert lookups._lookup_list("events", "EURGBP=X", list) == []
    assert calls == []
    assert store.values == {}


def test_lookup_list_returns_a_fresh_list_from_the_store() -> None:
    lookups, store = _lookups()
    lookups._lookup_list("search", "a", lambda: [1, 2])
    assert lookups._lookup_list("search", "a", lambda: [3]) == [1, 2]
    assert list(store.values.values()) == [(1, 2)]
    assert store.expiries == [9]


def test_lookup_list_keeps_an_empty_list_for_the_full_time_only_when_asked() -> None:
    lookups, store = _lookups()
    lookups._lookup_list("search", "a", list)
    lookups._lookup_list("search", "b", list, keep_empty=True)
    assert list(store.values.values()) == [(), ()]
    assert store.expiries == [CacheTtls().missing, 9]


def test_cache_version_is_positive_int() -> None:
    assert isinstance(_CACHE_VERSION, int)
    assert _CACHE_VERSION > 0
