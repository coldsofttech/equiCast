"""A stand-in for Yahoo Finance, so the whole stack runs end to end without a network.

``world`` installs a fake ``yfinance`` package that serves a small in-memory market. Everything
above it is real: the factory, the disk cache, the throttled Yahoo provider, the loaders and the
models. ``clock`` replaces waiting, so the provider's one-second spacing and retries cost nothing.
"""

import sys
import types
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from equicast.market._settings import CacheTtls
from equicast.market.providers import Provider, create_provider

from .endpoints import QUERY1
from .world import Clock, World

pytest.importorskip("diskcache")


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    fake = Clock()
    monkeypatch.setattr("time.monotonic", fake.monotonic)
    monkeypatch.setattr("time.time", fake.time)
    monkeypatch.setattr("time.sleep", fake.sleep)
    monkeypatch.setattr("random.uniform", lambda low, high: 1.0)
    monkeypatch.setattr("equicast.market.providers.yfinance._pacing._last_call", None, raising=True)
    monkeypatch.setattr(
        "equicast.market.providers.yfinance._pacing._last_history_call", None, raising=True
    )
    from equicast.market.providers.yfinance import _pacing

    _pacing._limiter.cache_clear()
    _pacing._history_limiter.cache_clear()
    return fake


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, clock: Clock) -> World:
    fake = World()

    class YfData:
        def get_raw_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
            return fake.raw_json(url, params or {})

    const = types.ModuleType("yfinance.const")
    const._QUERY1_URL_ = QUERY1  # type: ignore[attr-defined]
    data = types.ModuleType("yfinance.data")
    data.YfData = YfData  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", fake.module())
    monkeypatch.setitem(sys.modules, "yfinance.const", const)
    monkeypatch.setitem(sys.modules, "yfinance.data", data)
    return fake


@pytest.fixture
def cache_dir(tmp_path: Path) -> Path:
    return tmp_path / "market-cache"


@pytest.fixture
def market(world: World, cache_dir: Path) -> Iterator[Any]:
    """The provider an application would build: Yahoo behind a disk cache."""
    provider = create_provider(Provider.YAHOO_FINANCE, cache_dir)
    yield provider
    provider._cache._close()  # type: ignore[attr-defined]


@pytest.fixture
def make_market(world: World, cache_dir: Path) -> Iterator[Any]:
    """Build more providers on the same cache folder, as a restarted application would."""
    built: list[Any] = []

    def build(ttls: CacheTtls | None = None) -> Any:
        provider = create_provider(Provider.YAHOO_FINANCE, cache_dir, ttls)
        built.append(provider)
        return provider

    yield build
    for provider in built:
        provider._cache._close()


@pytest.fixture(autouse=True)
def _app_data_folder(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Keep the news image hosts a test learns in a temporary folder, not the user's own."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
