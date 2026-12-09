import sys
import types
from typing import Any

import pytest

from equicast.errors import MarketDataError
from equicast.market import Quote
from equicast.market.providers.yfinance._quote import _load_quote

from .conftest import FakeTickerObject


def _fast(price: Any, previous: Any = None, currency: Any = "USD") -> types.SimpleNamespace:
    return types.SimpleNamespace(last_price=price, previous_close=previous, currency=currency)


def test_the_current_price_is_used(ticker: FakeTickerObject) -> None:
    ticker.info = {
        "currentPrice": 200.5,
        "regularMarketPreviousClose": 199.0,
        "currency": "USD",
    }
    assert _load_quote("AAPL") == Quote(200.5, 199.0, "USD")


def test_symbol_is_passed_to_the_vendor(ticker: FakeTickerObject) -> None:
    ticker.info = {"currentPrice": 1.0}
    _load_quote("SAP.DE")
    assert ticker.symbol == "SAP.DE"


def test_the_regular_market_price_is_the_fallback(ticker: FakeTickerObject) -> None:
    ticker.info = {"regularMarketPrice": 10.0}
    assert _load_quote("X") == Quote(10.0, None, "")


def test_the_current_price_wins_over_the_regular_one(ticker: FakeTickerObject) -> None:
    ticker.info = {"currentPrice": 1.0, "regularMarketPrice": 2.0}
    quote = _load_quote("X")
    assert quote is not None
    assert quote.price == 1.0


def test_the_price_is_a_float(ticker: FakeTickerObject) -> None:
    ticker.info = {"currentPrice": 5}
    quote = _load_quote("X")
    assert quote is not None
    assert type(quote.price) is float


def test_fast_info_is_used_without_a_price_in_info(ticker: FakeTickerObject) -> None:
    ticker.info = {"currency": "EUR"}
    ticker.fast_info = _fast(12.5, 12.0, "GBP")
    assert _load_quote("X") == Quote(12.5, 12.0, "GBP")


def test_fast_info_replaces_the_previous_close_even_with_none(ticker: FakeTickerObject) -> None:
    ticker.info = {"regularMarketPreviousClose": 11.0}
    ticker.fast_info = _fast(12.5, None, "GBP")
    assert _load_quote("X") == Quote(12.5, None, "GBP")


def test_the_info_currency_is_kept_when_fast_info_has_none(ticker: FakeTickerObject) -> None:
    ticker.info = {"currency": "EUR"}
    ticker.fast_info = _fast(3.0, 2.0, None)
    assert _load_quote("X") == Quote(3.0, 2.0, "EUR")


def test_empty_info_uses_fast_info(ticker: FakeTickerObject) -> None:
    ticker.info = None
    ticker.fast_info = _fast(3.0, 2.0)
    assert _load_quote("X") == Quote(3.0, 2.0, "USD")


def test_fast_info_is_not_read_when_info_has_a_price(ticker: FakeTickerObject) -> None:
    ticker.info = {"currentPrice": 1.0}
    ticker.fast_info = None  # would fail if read
    assert _load_quote("X") is not None


@pytest.mark.parametrize("price", [None, "12", float("nan"), [1], {"a": 1}])
def test_an_unusable_fast_price_gives_none(ticker: FakeTickerObject, price: Any) -> None:
    ticker.info = {}
    ticker.fast_info = _fast(price)
    assert _load_quote("X") is None


def test_a_zero_info_price_is_kept_without_asking_fast_info(ticker: FakeTickerObject) -> None:
    ticker.info = {"currentPrice": 0, "regularMarketPrice": 0}
    ticker.fast_info = _fast(7.0)
    quote = _load_quote("X")
    assert quote is not None
    assert quote.price == 0.0


@pytest.mark.parametrize("previous", ["10", float("nan"), None, [1]])
def test_an_unusable_previous_close_is_none(ticker: FakeTickerObject, previous: Any) -> None:
    ticker.info = {"currentPrice": 1.0, "regularMarketPreviousClose": previous}
    quote = _load_quote("X")
    assert quote is not None
    assert quote.previous_close is None


def test_a_previous_close_is_kept_as_given(ticker: FakeTickerObject) -> None:
    ticker.info = {"currentPrice": 1.0, "regularMarketPreviousClose": 4}
    quote = _load_quote("X")
    assert quote is not None
    assert quote.previous_close == 4


def test_the_currency_is_text(ticker: FakeTickerObject) -> None:
    ticker.info = {"currentPrice": 1.0, "currency": "GBp"}
    quote = _load_quote("X")
    assert quote is not None
    assert quote.currency == "GBp"


def test_a_missing_fast_info_raises(ticker: FakeTickerObject) -> None:
    ticker.info = {}
    ticker.fast_info = None
    with pytest.raises(MarketDataError, match="could not load the price"):
        _load_quote("X")


def test_an_unreachable_vendor_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    error = OSError("down")

    class Broken:
        @property
        def info(self) -> Any:
            raise error

    module = types.ModuleType("yfinance")
    module.Ticker = lambda symbol: Broken()  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", module)
    with pytest.raises(MarketDataError) as caught:
        _load_quote("X")
    assert caught.value.__cause__ is error
