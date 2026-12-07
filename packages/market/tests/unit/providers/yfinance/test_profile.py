from datetime import UTC, datetime
from typing import Any

import pytest

from equicast_market import Officer
from equicast_market.providers.yfinance._profile import _address, _ceos, _first_trade_date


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
