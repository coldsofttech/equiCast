"""Fundamentals loading when the vendor fails."""

import sys
import types
from typing import Any

import pytest

from equicast_market import MarketDataError
from equicast_market.providers.yfinance import _fundamentals as fundamentals
from equicast_market.providers.yfinance._fundamentals import _load_fundamentals


class RaisingInfo:
    """A ticker whose ``info`` lookup fails, as when Yahoo cannot be reached."""

    def __init__(self, error: Exception) -> None:
        self.error = error

    @property
    def info(self) -> Any:
        raise self.error


def test_an_unreachable_vendor_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    error = OSError("down")
    module = types.ModuleType("yfinance")
    module.Ticker = lambda symbol: RaisingInfo(error)  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", module)
    with pytest.raises(MarketDataError, match="could not load the figures") as caught:
        _load_fundamentals("X")
    assert caught.value.__cause__ is error


def test_a_failing_constructor_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(symbol: str) -> None:
        raise RuntimeError("bad symbol")

    module = types.ModuleType("yfinance")
    module.Ticker = boom  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", module)
    with pytest.raises(MarketDataError):
        _load_fundamentals("X")


def test_module_exposes_the_loader() -> None:
    assert fundamentals._load_fundamentals is _load_fundamentals
