import sys
import types
from typing import Any, ClassVar

import pytest

from equicast.errors import MarketDataError
from equicast.market import InstrumentDetails
from equicast.market.providers.yfinance._details import _load_details


class FakeTicker:
    """Stands in for ``yfinance.Ticker``; attributes are set by each test."""

    info: ClassVar[Any] = {}
    isin: Any = ""
    info_error: Exception | None = None
    isin_error: Exception | None = None
    created_with: ClassVar[list[str]] = []

    def __init__(self, symbol: str) -> None:
        type(self).created_with.append(symbol)
        self.symbol = symbol
        error = type(self).construct_error
        if error is not None:
            raise error

    construct_error: Exception | None = None

    def __getattribute__(self, name: str) -> Any:
        cls = type(self)
        if name == "info" and cls.info_error is not None:
            raise cls.info_error
        if name == "isin" and cls.isin_error is not None:
            raise cls.isin_error
        return object.__getattribute__(self, name)


@pytest.fixture(autouse=True)
def ticker(monkeypatch: pytest.MonkeyPatch) -> type[FakeTicker]:
    FakeTicker.info = {}
    FakeTicker.isin = ""
    FakeTicker.info_error = None
    FakeTicker.isin_error = None
    FakeTicker.construct_error = None
    FakeTicker.created_with = []
    module = types.ModuleType("yfinance")
    module.Ticker = FakeTicker  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", module)
    return FakeTicker


def test_details_are_built_from_the_vendor_info(ticker: type[FakeTicker]) -> None:
    ticker.info = {
        "quoteType": "EQUITY",
        "longName": "Apple Inc.",
        "shortName": "Apple",
        "exchange": "NMS",
        "website": "https://www.apple.com",
    }
    ticker.isin = "US0378331005"
    assert _load_details("AAPL") == InstrumentDetails(
        symbol="AAPL",
        name="Apple Inc.",
        exchange="NMS",
        quote_type="EQUITY",
        isin="US0378331005",
        tax_domicile="US",
        website="https://www.apple.com",
    )


def test_the_symbol_is_passed_to_the_vendor(ticker: type[FakeTicker]) -> None:
    _load_details("SAP.DE")
    assert ticker.created_with == ["SAP.DE"]


def test_the_symbol_is_kept_as_given(ticker: type[FakeTicker]) -> None:
    ticker.info = {"quoteType": "EQUITY"}
    details = _load_details("sap.de")
    assert details is not None
    assert details.symbol == "sap.de"


@pytest.mark.parametrize("info", [{}, None, {"quoteType": ""}, {"quoteType": None}, {"a": 1}])
def test_nothing_on_record_gives_none(ticker: type[FakeTicker], info: Any) -> None:
    ticker.info = info
    assert _load_details("NOPE") is None


def test_the_short_name_is_used_without_a_long_name(ticker: type[FakeTicker]) -> None:
    ticker.info = {"quoteType": "EQUITY", "shortName": "Apple"}
    details = _load_details("AAPL")
    assert details is not None
    assert details.name == "Apple"


def test_missing_fields_are_empty_strings(ticker: type[FakeTicker]) -> None:
    ticker.info = {"quoteType": "EQUITY"}
    assert _load_details("X") == InstrumentDetails(symbol="X", quote_type="EQUITY")


@pytest.mark.parametrize(
    ("isin", "kept"),
    [
        ("US0378331005", True),
        ("de0007164600", True),
        ("", False),
        ("-", False),
        ("US037833100", False),
        ("US03783310055", False),
        ("120378331005", False),
        ("1S0378331005", False),
        (None, False),
    ],
)
def test_only_a_well_formed_isin_is_kept(ticker: type[FakeTicker], isin: Any, kept: bool) -> None:
    ticker.info = {"quoteType": "EQUITY"}
    ticker.isin = isin
    details = _load_details("X")
    assert details is not None
    assert details.isin == (isin if kept else "")
    assert details.tax_domicile == (isin[:2] if kept else "")


def test_a_failing_isin_lookup_is_ignored(ticker: type[FakeTicker]) -> None:
    ticker.info = {"quoteType": "EQUITY", "longName": "Apple Inc."}
    ticker.isin_error = RuntimeError("no isin")
    details = _load_details("AAPL")
    assert details is not None
    assert (details.isin, details.tax_domicile) == ("", "")
    assert details.name == "Apple Inc."


def test_fund_website_comes_from_the_fund_family(ticker: type[FakeTicker]) -> None:
    ticker.info = {"quoteType": "ETF", "fundFamily": "Vanguard", "longName": "Total Market"}
    details = _load_details("VTI")
    assert details is not None
    assert details.website == "https://www.vanguard.com"


def test_fund_website_falls_back_to_the_name(ticker: type[FakeTicker]) -> None:
    ticker.info = {"quoteType": "ETF", "longName": "iShares Core S&P 500"}
    details = _load_details("IVV")
    assert details is not None
    assert details.website == "https://www.ishares.com"


def test_own_website_beats_the_fund_family(ticker: type[FakeTicker]) -> None:
    ticker.info = {
        "quoteType": "ETF",
        "website": "https://own.example",
        "fundFamily": "Vanguard",
    }
    details = _load_details("X")
    assert details is not None
    assert details.website == "https://own.example"


def test_index_website_comes_from_the_provider(ticker: type[FakeTicker]) -> None:
    ticker.info = {"quoteType": "INDEX", "longName": "FTSE 100"}
    details = _load_details("^FTSE")
    assert details is not None
    assert details.website == "https://www.lseg.com"


def test_a_non_index_name_does_not_get_an_index_website(ticker: type[FakeTicker]) -> None:
    ticker.info = {"quoteType": "EQUITY", "longName": "FTSE Holdings"}
    details = _load_details("X")
    assert details is not None
    assert details.website == ""


def test_an_unreachable_vendor_raises(ticker: type[FakeTicker]) -> None:
    error = OSError("down")
    ticker.info_error = error
    with pytest.raises(MarketDataError, match="could not load the instrument") as caught:
        _load_details("AAPL")
    assert caught.value.__cause__ is error


def test_a_failing_constructor_raises(ticker: type[FakeTicker]) -> None:
    ticker.construct_error = RuntimeError("bad symbol")
    with pytest.raises(MarketDataError):
        _load_details("AAPL")
