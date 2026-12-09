import sys
import threading
import types
from typing import Any

import pytest

from equicast.errors import MarketDataError
from equicast.market import Instrument
from equicast.market.providers.yfinance._search import _search_instruments, _website


class FakeYahoo:
    """A fake ``yfinance`` module with ``Search`` and ``Ticker``."""

    def __init__(self) -> None:
        self.quotes: Any = []
        self.infos: dict[str, Any] = {}
        self.search_error: Exception | None = None
        self.info_errors: dict[str, Exception] = {}
        self.search_calls: list[tuple[str, dict[str, Any]]] = []
        self.info_calls: list[str] = []
        self._lock = threading.Lock()

    def install(self, monkeypatch: pytest.MonkeyPatch) -> None:
        outer = self
        module = types.ModuleType("yfinance")

        class Search:
            def __init__(self, query: str, **kwargs: Any) -> None:
                outer.search_calls.append((query, kwargs))
                if outer.search_error is not None:
                    raise outer.search_error
                self.quotes = outer.quotes

        class Ticker:
            def __init__(self, symbol: str) -> None:
                self.symbol = symbol

            @property
            def info(self) -> Any:
                with outer._lock:
                    outer.info_calls.append(self.symbol)
                if self.symbol in outer.info_errors:
                    raise outer.info_errors[self.symbol]
                return outer.infos.get(self.symbol, {})

        module.Search = Search  # type: ignore[attr-defined]
        module.Ticker = Ticker  # type: ignore[attr-defined]
        monkeypatch.setitem(sys.modules, "yfinance", module)


@pytest.fixture
def yahoo(monkeypatch: pytest.MonkeyPatch) -> FakeYahoo:
    fake = FakeYahoo()
    fake.install(monkeypatch)
    return fake


def _quote(symbol: str, **fields: Any) -> dict[str, Any]:
    return {"symbol": symbol, "quoteType": "EQUITY", **fields}


# --- _website -----------------------------------------------------------------------------------


def test_website_is_the_vendors(yahoo: FakeYahoo) -> None:
    yahoo.infos["AAPL"] = {"website": "https://www.apple.com"}
    assert _website("AAPL") == "https://www.apple.com"


def test_website_falls_back_to_the_fund_family(yahoo: FakeYahoo) -> None:
    yahoo.infos["VTI"] = {"fundFamily": "Vanguard"}
    assert _website("VTI") == "https://www.vanguard.com"


def test_website_falls_back_to_the_fund_name(yahoo: FakeYahoo) -> None:
    yahoo.infos["IVV"] = {"longName": "iShares Core S&P 500"}
    assert _website("IVV") == "https://www.ishares.com"


def test_website_falls_back_to_the_index_provider(yahoo: FakeYahoo) -> None:
    yahoo.infos["^FTSE"] = {"quoteType": "INDEX", "longName": "FTSE 100"}
    assert _website("^FTSE") == "https://www.lseg.com"


def test_website_is_empty_when_nothing_matches(yahoo: FakeYahoo) -> None:
    yahoo.infos["X"] = {"longName": "Unknown Capital"}
    assert _website("X") == ""


def test_website_is_empty_when_the_lookup_fails(yahoo: FakeYahoo) -> None:
    yahoo.info_errors["X"] = OSError("down")
    assert _website("X") == ""


def test_website_is_empty_without_info(yahoo: FakeYahoo) -> None:
    yahoo.infos["X"] = None
    assert _website("X") == ""


# --- _search_instruments -------------------------------------------------------------------------


def test_search_asks_for_matches_without_news(yahoo: FakeYahoo) -> None:
    _search_instruments("apple", 7)
    assert yahoo.search_calls == [("apple", {"max_results": 7, "news_count": 0})]


def test_instruments_are_built_from_the_quotes(yahoo: FakeYahoo) -> None:
    yahoo.quotes = [
        _quote(
            "AAPL",
            longname="Apple Inc.",
            shortname="Apple",
            exchDisp="NASDAQ",
            exchange="NMS",
            typeDisp="Equity",
        )
    ]
    yahoo.infos["AAPL"] = {"website": "https://www.apple.com"}
    assert _search_instruments("apple", 10) == [
        Instrument("AAPL", "Apple Inc.", "NASDAQ", "Equity", "https://www.apple.com")
    ]


def test_fallback_names_and_types_are_used(yahoo: FakeYahoo) -> None:
    yahoo.quotes = [_quote("AAPL", shortname="Apple", exchange="NMS")]
    [found] = _search_instruments("apple", 10)
    assert (found.name, found.exchange, found.instrument_type) == ("Apple", "NMS", "EQUITY")


def test_missing_fields_are_empty(yahoo: FakeYahoo) -> None:
    yahoo.quotes = [{"symbol": "X"}]
    assert _search_instruments("x", 10) == [Instrument("X")]


def test_matches_keep_the_vendors_order(yahoo: FakeYahoo) -> None:
    yahoo.quotes = [_quote("B"), _quote("A"), _quote("C")]
    assert [i.symbol for i in _search_instruments("x", 10)] == ["B", "A", "C"]


def test_each_match_gets_its_own_website(yahoo: FakeYahoo) -> None:
    yahoo.quotes = [_quote("A"), _quote("B"), _quote("C")]
    yahoo.infos = {"A": {"website": "https://a.example"}, "C": {"website": "https://c.example"}}
    assert [i.website for i in _search_instruments("x", 10)] == [
        "https://a.example",
        "",
        "https://c.example",
    ]
    assert sorted(yahoo.info_calls) == ["A", "B", "C"]


def test_a_failing_website_lookup_keeps_the_match(yahoo: FakeYahoo) -> None:
    yahoo.quotes = [_quote("A"), _quote("B")]
    yahoo.info_errors["A"] = OSError("down")
    assert [i.symbol for i in _search_instruments("x", 10)] == ["A", "B"]


@pytest.mark.parametrize("kind", ["OPTION", "MONEY_MARKET", "option", "Money_Market"])
def test_unsupported_types_are_left_out(yahoo: FakeYahoo, kind: str) -> None:
    yahoo.quotes = [_quote("A", quoteType=kind), _quote("B")]
    assert [i.symbol for i in _search_instruments("x", 10)] == ["B"]


@pytest.mark.parametrize("kind", ["ETF", "INDEX", "MUTUALFUND", "CRYPTOCURRENCY", None, ""])
def test_other_types_are_kept(yahoo: FakeYahoo, kind: str | None) -> None:
    yahoo.quotes = [_quote("A", quoteType=kind)]
    assert len(_search_instruments("x", 10)) == 1


@pytest.mark.parametrize("symbol", [None, ""])
def test_quotes_without_a_symbol_are_left_out(yahoo: FakeYahoo, symbol: str | None) -> None:
    yahoo.quotes = [{"symbol": symbol, "quoteType": "EQUITY"}, _quote("B")]
    assert [i.symbol for i in _search_instruments("x", 10)] == ["B"]


def test_no_matches_gives_an_empty_list(yahoo: FakeYahoo) -> None:
    yahoo.quotes = []
    assert _search_instruments("nothing", 10) == []
    assert yahoo.info_calls == []


def test_only_unsupported_matches_give_an_empty_list(yahoo: FakeYahoo) -> None:
    yahoo.quotes = [_quote("A", quoteType="OPTION")]
    assert _search_instruments("x", 10) == []


def test_a_failed_search_raises(yahoo: FakeYahoo) -> None:
    error = OSError("down")
    yahoo.search_error = error
    with pytest.raises(MarketDataError, match="could not search Yahoo Finance") as caught:
        _search_instruments("x", 10)
    assert caught.value.__cause__ is error
