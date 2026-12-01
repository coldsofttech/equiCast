import sys
import types
from datetime import UTC, datetime
from typing import Any

import pytest

from equicast_market import CompanyProfile, MarketDataError, Officer
from equicast_market.providers.yfinance.profile import (
    _address,
    _ceos,
    _first_trade_date,
    load_profile,
)

from .conftest import FakeTickerObject

BASE = {"quoteType": "EQUITY"}


# --- _address -----------------------------------------------------------------------------------


def test_address_joins_the_parts() -> None:
    info = {
        "address1": "One Apple Park Way",
        "address2": "Building 1",
        "city": "Cupertino",
        "state": "CA",
        "zip": "95014",
    }
    assert _address(info) == "One Apple Park Way, Building 1, Cupertino, CA 95014"


def test_address_skips_missing_parts() -> None:
    assert _address({"address1": "1 Main St", "city": "Town"}) == "1 Main St, Town"
    assert _address({"state": "CA"}) == "CA"
    assert _address({"zip": "95014"}) == "95014"


@pytest.mark.parametrize("info", [{}, {"address1": None, "city": ""}, {"city": "   "}])
def test_address_is_empty_without_parts(info: dict[str, Any]) -> None:
    assert _address(info) == ""


def test_address_strips_whitespace() -> None:
    assert _address({"address1": " 1 Main St ", "city": " Town "}) == "1 Main St, Town"


# --- _first_trade_date --------------------------------------------------------------------------


def test_first_trade_date_from_milliseconds() -> None:
    millis = int(datetime(1980, 12, 12, 14, tzinfo=UTC).timestamp() * 1000)
    assert _first_trade_date({"firstTradeDateMilliseconds": millis}) == "1980-12-12"


def test_first_trade_date_from_epoch_seconds() -> None:
    seconds = int(datetime(1999, 1, 22, 14, tzinfo=UTC).timestamp())
    assert _first_trade_date({"firstTradeDateEpochUtc": seconds}) == "1999-01-22"


def test_milliseconds_win_over_seconds() -> None:
    info = {
        "firstTradeDateMilliseconds": int(datetime(1980, 1, 2, tzinfo=UTC).timestamp() * 1000),
        "firstTradeDateEpochUtc": int(datetime(1999, 1, 2, tzinfo=UTC).timestamp()),
    }
    assert _first_trade_date(info) == "1980-01-02"


def test_a_zero_epoch_is_the_unix_epoch() -> None:
    assert _first_trade_date({"firstTradeDateMilliseconds": 0}) == "1970-01-01"


def test_a_date_before_1970_is_supported() -> None:
    millis = int(datetime(1960, 5, 5, 12, tzinfo=UTC).timestamp() * 1000)
    assert _first_trade_date({"firstTradeDateMilliseconds": millis}) == "1960-05-05"


@pytest.mark.parametrize(
    "info", [{}, {"firstTradeDateMilliseconds": None}, {"firstTradeDateEpochUtc": "x"}]
)
def test_first_trade_date_is_empty_when_unknown(info: dict[str, Any]) -> None:
    assert _first_trade_date(info) == ""


# --- _ceos --------------------------------------------------------------------------------------


def test_only_ceos_are_listed() -> None:
    info = {
        "companyOfficers": [
            {"name": "Tim Cook", "title": "CEO & Director"},
            {"name": "Luca Maestri", "title": "CFO"},
            {"name": "Jane Roe", "title": "Chief Executive Officer"},
            {"name": "Joe Poe", "title": "chief executive"},
        ]
    }
    assert _ceos(info) == (
        Officer("Tim Cook", "CEO & Director"),
        Officer("Jane Roe", "Chief Executive Officer"),
        Officer("Joe Poe", "chief executive"),
    )


def test_ceo_match_is_case_insensitive_and_whole_word() -> None:
    info = {"companyOfficers": [{"name": "A", "title": "ceo"}, {"name": "B", "title": "Ceoxyz"}]}
    assert _ceos(info) == (Officer("A", "ceo"),)


def test_the_executive_team_is_the_fallback() -> None:
    info = {"executiveTeam": [{"name": "Kim", "title": "CEO"}]}
    assert _ceos(info) == (Officer("Kim", "CEO"),)


def test_the_fallback_is_used_when_officers_hold_no_ceo() -> None:
    info = {
        "companyOfficers": [{"name": "A", "title": "CFO"}],
        "executiveTeam": [{"name": "Kim", "title": "CEO"}],
    }
    assert _ceos(info) == (Officer("Kim", "CEO"),)


def test_officers_win_over_the_team() -> None:
    info = {
        "companyOfficers": [{"name": "A", "title": "CEO"}],
        "executiveTeam": [{"name": "Kim", "title": "CEO"}],
    }
    assert _ceos(info) == (Officer("A", "CEO"),)


def test_officers_without_a_name_or_that_are_not_mappings_are_skipped() -> None:
    info = {"companyOfficers": [{"name": "", "title": "CEO"}, "x", None, {"title": "CEO"}]}
    assert _ceos(info) == ()


@pytest.mark.parametrize("info", [{}, {"companyOfficers": None}, {"companyOfficers": []}])
def test_no_officers_gives_an_empty_tuple(info: dict[str, Any]) -> None:
    assert _ceos(info) == ()


# --- load_profile -------------------------------------------------------------------------------


def test_symbol_is_passed_to_the_vendor(ticker: FakeTickerObject) -> None:
    ticker.info = dict(BASE)
    load_profile("SAP.DE")
    assert ticker.symbol == "SAP.DE"


@pytest.mark.parametrize("info", [{}, None, {"quoteType": ""}, {"quoteType": None}, {"a": 1}])
def test_nothing_on_record_gives_none(ticker: FakeTickerObject, info: Any) -> None:
    ticker.info = info
    assert load_profile("X") is None


def test_only_a_quote_type_gives_an_empty_profile(ticker: FakeTickerObject) -> None:
    ticker.info = dict(BASE)
    assert load_profile("X") == CompanyProfile()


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
    assert load_profile("AAPL") == CompanyProfile(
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
    profile = load_profile("X")
    assert profile is not None
    assert profile.employees == 1234
    assert type(profile.employees) is int


@pytest.mark.parametrize("value", [None, "many", float("nan"), True])
def test_unusable_employees_are_none(ticker: FakeTickerObject, value: Any) -> None:
    ticker.info = {**BASE, "fullTimeEmployees": value}
    profile = load_profile("X")
    assert profile is not None
    assert profile.employees is None


def test_zero_employees_are_kept(ticker: FakeTickerObject) -> None:
    ticker.info = {**BASE, "fullTimeEmployees": 0}
    profile = load_profile("X")
    assert profile is not None
    assert profile.employees == 0


def test_fund_website_comes_from_the_fund_family(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "ETF", "fundFamily": "Vanguard"}
    profile = load_profile("VTI")
    assert profile is not None
    assert profile.website == "https://www.vanguard.com"


def test_fund_website_falls_back_to_the_name(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "ETF", "longName": "iShares Core S&P 500"}
    profile = load_profile("IVV")
    assert profile is not None
    assert profile.website == "https://www.ishares.com"


def test_own_website_beats_the_fund_family(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "ETF", "website": "https://own.example", "fundFamily": "Vanguard"}
    profile = load_profile("X")
    assert profile is not None
    assert profile.website == "https://own.example"


def test_index_website_comes_from_the_provider(ticker: FakeTickerObject) -> None:
    ticker.info = {"quoteType": "INDEX", "longName": "FTSE 100"}
    profile = load_profile("^FTSE")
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
        load_profile("X")
    assert caught.value.__cause__ is error
