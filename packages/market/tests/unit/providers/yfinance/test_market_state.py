from typing import Any

import pytest

from equicast_market import MarketDataError
from equicast_market.providers.yfinance._market_state import _load_market_open

from .conftest import FakeTickerObject


@pytest.mark.parametrize("state", ["REGULAR", "regular", "Regular"])
def test_the_regular_session_is_open(ticker: FakeTickerObject, state: str) -> None:
    ticker.info = {"marketState": state}
    assert _load_market_open("AAPL") is True


@pytest.mark.parametrize("state", ["PRE", "POST", "PREPRE", "POSTPOST", "CLOSED", "unknown"])
def test_anything_else_is_not_open(ticker: FakeTickerObject, state: str) -> None:
    ticker.info = {"marketState": state}
    assert _load_market_open("AAPL") is False


@pytest.mark.parametrize("info", [{}, None, {"marketState": None}, {"marketState": ""}, {"a": 1}])
def test_no_state_gives_none(ticker: FakeTickerObject, info: Any) -> None:
    ticker.info = info
    assert _load_market_open("AAPL") is None


def test_a_non_text_state_is_not_open(ticker: FakeTickerObject) -> None:
    ticker.info = {"marketState": 5}
    assert _load_market_open("AAPL") is False


def test_the_symbol_is_passed_to_the_vendor(ticker: FakeTickerObject) -> None:
    ticker.info = {"marketState": "REGULAR"}
    _load_market_open("SAP.DE")
    assert ticker.symbol == "SAP.DE"


def test_a_failing_lookup_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys
    import types

    error = OSError("down")

    class Broken:
        @property
        def info(self) -> Any:
            raise error

    module = types.ModuleType("yfinance")
    module.Ticker = lambda symbol: Broken()  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", module)
    with pytest.raises(MarketDataError, match="could not load the market state") as caught:
        _load_market_open("AAPL")
    assert caught.value.__cause__ is error
