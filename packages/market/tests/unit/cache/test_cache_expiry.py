"""Time to live, clearing and persistence."""

import dataclasses
from pathlib import Path
from typing import Any

import pytest

from equicast_market._models import InstrumentDetails
from equicast_market.cache import _CACHE_VERSION, CachedProvider
from equicast_market.config._settings import CacheTtls

from .fakes import ARTICLE, BAR, INSTRUMENT, FakeProvider


def test_ttls_defaults() -> None:
    ttls = CacheTtls()
    day = 24 * 60 * 60
    for field in ("search", "details", "profile", "fundamentals", "history", "events"):
        assert getattr(ttls, field) == day
    assert ttls.dividends == day
    assert ttls.icon == day
    assert ttls.news == 15 * 60
    assert ttls.market_open == 60


def test_ttls_are_frozen_and_overridable() -> None:
    assert CacheTtls(news=5).news == 5
    with pytest.raises(dataclasses.FrozenInstanceError):
        CacheTtls().news = 1  # type: ignore[misc]


def test_entries_use_their_ttl(
    vendor: FakeProvider, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ttls = CacheTtls(search=1, details=2, news=3, market_open=4, icon=5, history=6)
    provider = CachedProvider(vendor, tmp_path / "c", ttls)
    seen: dict[str, float] = {}
    original = provider._cache._set

    def spy(key: Any, value: Any, expire: float | None = None, **kwargs: Any) -> Any:
        seen[key[1]] = expire  # type: ignore[assignment]
        return original(key, value, expire=expire, **kwargs)

    monkeypatch.setattr(provider._cache, "_set", spy)
    vendor.results.update(
        search=[INSTRUMENT],
        details=InstrumentDetails("A"),
        news=[ARTICLE],
        market_open=True,
        icon=b"x",
        history=[BAR],
    )
    provider.search("a")
    provider.details("A")
    provider.news("A")
    provider.market_open("A")
    provider.icon("a.com")
    provider.history("A")
    assert seen == {
        "search": 1,
        "details": 2,
        "news": 3,
        "market_open": 4,
        "icon": 5,
        "history": 6,
    }
    provider._cache._close()


def test_expired_entry_is_fetched_again(
    vendor: FakeProvider, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import time

    provider = CachedProvider(vendor, tmp_path / "c", CacheTtls(search=10))
    vendor.results["search"] = [INSTRUMENT]
    provider.search("a")
    now = time.time()
    monkeypatch.setattr(time, "time", lambda: now + 11)
    provider.search("a")
    assert vendor.count("search") == 2
    provider._cache._close()


def test_no_connection_is_left_open_between_calls(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    import shutil

    vendor.results.update(search=[INSTRUMENT])
    cached.search("a")
    # Windows refuses to delete a folder holding an open database.
    shutil.rmtree(cached._cache._directory)


def test_clear_forgets_everything(cached: CachedProvider, vendor: FakeProvider) -> None:
    vendor.results.update(search=[INSTRUMENT], details=InstrumentDetails("A"), icon=b"x")
    cached.search("a")
    cached.details("A")
    cached.icon("a.com")
    cached.clear()
    cached.search("a")
    cached.details("A")
    cached.icon("a.com")
    assert vendor.count("search") == 2
    assert vendor.count("details") == 2
    assert vendor.count("icon") == 2


def test_cache_survives_a_restart(vendor: FakeProvider, tmp_path: Path) -> None:
    vendor.results["search"] = [INSTRUMENT]
    first = CachedProvider(vendor, tmp_path / "c")
    first.search("apple")
    first._cache._close()
    second = CachedProvider(vendor, tmp_path / "c")
    assert second.search("apple") == [INSTRUMENT]
    assert vendor.count("search") == 1
    second._cache._close()


def test_a_different_cache_version_is_not_reused(
    vendor: FakeProvider, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import equicast_market.cache._lookup as cache_module

    vendor.results["search"] = [INSTRUMENT]
    first = CachedProvider(vendor, tmp_path / "c")
    first.search("apple")
    first._cache._close()
    monkeypatch.setattr(cache_module, "_CACHE_VERSION", _CACHE_VERSION + 1)
    second = CachedProvider(vendor, tmp_path / "c")
    second.search("apple")
    assert vendor.count("search") == 2
    second._cache._close()


def test_directory_is_created(vendor: FakeProvider, tmp_path: Path) -> None:
    target = tmp_path / "nested" / "cache"
    provider = CachedProvider(vendor, target)
    assert target.is_dir()
    provider._cache._close()
