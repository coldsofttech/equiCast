"""More profile tests: load."""

import sys
import types
from datetime import UTC, datetime
from typing import Any

import pytest

from equicast.errors import MarketDataError
from equicast.market import CompanyProfile, Officer
from equicast.market.providers.yfinance._profile import _load_profile

from .conftest import FakeTickerObject

BASE = {"quoteType": "EQUITY"}


def test_symbol_is_passed_to_the_vendor(ticker: FakeTickerObject) -> None:
    ticker.info = dict(BASE)
    _load_profile("SAP.DE")
    assert ticker.symbol == "SAP.DE"


@pytest.mark.parametrize("info", [{}, None, {"quoteType": ""}, {"quoteType": None}, {"a": 1}])
def test_nothing_on_record_gives_none(ticker: FakeTickerObject, info: Any) -> None:
    ticker.info = info
    assert _load_profile("X") is None


def test_only_a_quote_type_gives_an_empty_profile(ticker: FakeTickerObject) -> None:
    ticker.info = dict(BASE)
    assert _load_profile("X") == CompanyProfile()


def test_every_field_is_mapped(ticker: FakeTickerObject) -> None:
    ticker.info = {
        **BASE,
        "longBusinessSummary": " Makes phones. ",
        "sector": "Technology",
        "industry": "Consumer Electronics",
        "website": "https://www.apple.com",
        "address1": "One Apple Park Way",
        "city": "Cupertino",
        "state": "CA",
        "zip": "95014",
        "country": "United States",
        "region": "us",
        "fullTimeEmployees": 164000,
        "firstTradeDateMilliseconds": int(
            datetime(1980, 12, 12, 14, tzinfo=UTC).timestamp() * 1000
        ),
        "companyOfficers": [{"name": "Tim Cook", "title": "CEO"}],
    }
    assert _load_profile("AAPL") == CompanyProfile(
        description="Makes phones.",
        sector="Technology",
        industry="Consumer Electronics",
        website="https://www.apple.com",
        address="One Apple Park Way, Cupertino, CA 95014",
        country="United States",
        region="us",
        employees=164000,
        first_trade_date="1980-12-12",
        ceos=(Officer("Tim Cook", "CEO"),),
    )


def test_employees_are_a_whole_number(ticker: FakeTickerObject) -> None:
    ticker.info = {**BASE, "fullTimeEmployees": 1234.0}
    profile = _load_profile("X")
    assert profile is not None
    assert profile.employees == 1234
    assert type(profile.employees) is int


@pytest.mark.parametrize("value", [None, "many", float("nan"), True])
def test_unusable_employees_are_none(ticker: FakeTickerObject, value: Any) -> None:
    ticker.info = {**BASE, "fullTimeEmployees": value}
    profile = _load_profile("X")
    assert profile is not None
    assert profile.employees is None


def test_zero_employees_are_kept(ticker: FakeTickerObject) -> None:
    ticker.info = {**BASE, "fullTimeEmployees": 0}
    profile = _load_profile("X")
    assert profile is not None
    assert profile.employees == 0


def test_fund_website_comes_from_the_fund_family(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "ETF", "fundFamily": "Vanguard"}
    profile = _load_profile("VTI")
    assert profile is not None
    assert profile.website == "https://www.vanguard.com"


def test_fund_website_falls_back_to_the_name(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "ETF", "longName": "iShares Core S&P 500"}
    profile = _load_profile("IVV")
    assert profile is not None
    assert profile.website == "https://www.ishares.com"


def test_own_website_beats_the_fund_family(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "ETF", "website": "https://own.example", "fundFamily": "Vanguard"}
    profile = _load_profile("X")
    assert profile is not None
    assert profile.website == "https://own.example"


def test_index_website_comes_from_the_provider(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "INDEX", "longName": "FTSE 100"}
    profile = _load_profile("^FTSE")
    assert profile is not None
    assert profile.website == "https://www.lseg.com"


def test_an_unreachable_vendor_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    error = OSError("down")

    class Broken:
        @property
        def info(self) -> Any:
            raise error

    module = types.ModuleType("yfinance")
    module.Ticker = lambda symbol: Broken()  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", module)
    with pytest.raises(MarketDataError, match="could not load the company profile") as caught:
        _load_profile("X")
    assert caught.value.__cause__ is error
