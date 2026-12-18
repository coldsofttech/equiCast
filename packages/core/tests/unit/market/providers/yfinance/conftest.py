import random
import sys
import time
import types
from collections.abc import Callable
from typing import Any, ClassVar

import pytest

from equicast.market.providers.yfinance import _pacing as module
from equicast.market.providers.yfinance._failures import _forget_failures

from .clock import Clock

QUERY1 = "https://query1.finance.yahoo.com"


class FakeYfData:
    """Replaces ``yfinance.data.YfData``: answers come from ``script``, one per call."""

    script: ClassVar[list[Any]] = []
    calls: ClassVar[list[tuple[str, dict[str, Any] | None]]] = []

    def get_raw_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
        type(self).calls.append((url, params))
        item = type(self).script.pop(0) if type(self).script else {}
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture(autouse=True)
def _fresh_info() -> None:
    """Forget the kept ``info`` so one test's fake data never reaches the next."""
    from equicast.market.providers.yfinance._info import _clear_info

    _clear_info()


@pytest.fixture
def yf_data(monkeypatch: pytest.MonkeyPatch) -> type[FakeYfData]:
    """Install fake ``yfinance.const`` and ``yfinance.data`` modules and return the fake client."""
    FakeYfData.script = []
    FakeYfData.calls = []
    root = types.ModuleType("yfinance")
    const = types.ModuleType("yfinance.const")
    const._QUERY1_URL_ = QUERY1  # type: ignore[attr-defined]
    data = types.ModuleType("yfinance.data")
    data.YfData = FakeYfData  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", root)
    monkeypatch.setitem(sys.modules, "yfinance.const", const)
    monkeypatch.setitem(sys.modules, "yfinance.data", data)
    return FakeYfData


@pytest.fixture
def sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Skip real waiting and record the pauses."""
    recorded: list[float] = []
    monkeypatch.setattr("time.sleep", recorded.append)
    return recorded


Script = Callable[..., None]


class FakeTickerObject:
    """A configurable ``yfinance.Ticker``: set attributes, or make a call raise via ``fail``."""

    def __init__(self) -> None:
        self.symbol = ""
        self.info: Any = {}
        self.dividends: Any = None
        self.history_metadata: Any = {}
        self.fast_info: Any = None
        self.fail: dict[str, Exception] = {}
        self.results: dict[str, Any] = {}
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def _call(self, name: str, **kwargs: Any) -> Any:
        self.calls.append((name, kwargs))
        if name in self.fail:
            raise self.fail[name]
        return self.results.get(name)

    def get_news(self, count: int = 10) -> Any:
        return self._call("get_news", count=count)

    def history(self, **kwargs: Any) -> Any:
        return self._call("history", **kwargs)

    def get_dividends(self) -> Any:
        return self._call("get_dividends")

    def get_splits(self) -> Any:
        return self._call("get_splits")

    def get_upgrades_downgrades(self) -> Any:
        return self._call("get_upgrades_downgrades")

    def get_earnings_dates(self, limit: int = 12) -> Any:
        return self._call("get_earnings_dates", limit=limit)

    def called(self, name: str) -> bool:
        return any(called == name for called, _ in self.calls)


@pytest.fixture
def ticker(monkeypatch: pytest.MonkeyPatch) -> FakeTickerObject:
    """Install a fake ``yfinance`` whose ``Ticker(symbol)`` always returns this one object."""
    instance = FakeTickerObject()
    module = types.ModuleType("yfinance")

    def make(symbol: str) -> FakeTickerObject:
        instance.symbol = symbol
        return instance

    module.Ticker = make  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", module)
    return instance


@pytest.fixture(autouse=True)
def _no_remembered_failures() -> None:
    _forget_failures()


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    fake = Clock()
    monkeypatch.setattr(time, "monotonic", fake.monotonic)
    monkeypatch.setattr(time, "sleep", fake.sleep)
    monkeypatch.setattr(random, "uniform", lambda low, high: 1.0)
    monkeypatch.setattr(module, "_last_call", None)
    monkeypatch.setattr(module, "_last_history_call", None)
    module._limiter.cache_clear()
    module._history_limiter.cache_clear()
    module._spacing_lock.cache_clear()
    return fake
