from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from equicast._config import _catalog as catalog
from equicast.community import _tickers as module
from equicast.community._tickers import (
    CommunityTickers,
    _community_cache_path,
    ticker_request_url,
)
from equicast.errors import ValidationError
from equicast.screener._listings import _catalog as listings

from .conftest import Server, write_json

SEED_FILE = Path(module.__file__).parent / "data" / "tickers.json"
_SETTINGS = catalog._section("tickers", catalog._TICKERS)
CACHE_FILE = _SETTINGS["cache_file"]
COMMUNITY_URL = _SETTINGS["community_url"]
CONFIG_DIR = _SETTINGS["config_dir"]
FETCH_TIMEOUT = _SETTINGS["fetch_timeout"]
ISSUE_LABEL = _SETTINGS["issue_label"]
ISSUES_URL = _SETTINGS["issues_url"]
MAX_LIST_BYTES = _SETTINGS["max_list_bytes"]
MAX_REQUEST_SYMBOL = _SETTINGS["max_request_symbol"]
REPORT_TEMPLATE = _SETTINGS["report_template"]

APPLE = {"symbol": "AAPL", "name": "Apple Inc.", "type": "EQUITY", "exchange": "NMS"}


@pytest.fixture(autouse=True)
def _clean_extra() -> Iterator[None]:
    listings.set_extra_listings([])
    yield
    listings.set_extra_listings([])


def make(tmp_path: Path, *entries: Any) -> CommunityTickers:
    write_json(tmp_path / "seed.json", {"listings": list(entries)})
    return CommunityTickers(tmp_path / "cache.json", seed_path=tmp_path / "seed.json")


def query(url: str) -> dict[str, str]:
    from urllib.parse import parse_qsl, urlparse

    return dict(parse_qsl(urlparse(url).query))


# --- configuration ------------------------------------------------------------------------------


def test_the_settings_come_from_the_configuration() -> None:
    assert COMMUNITY_URL == "https://coldsofttech.github.io/equiCast/tickers.json"
    assert (CONFIG_DIR, CACHE_FILE) == ("Config", "tickers.json")
    assert (MAX_LIST_BYTES, FETCH_TIMEOUT) == (2_000_000, 10)
    assert ISSUES_URL == "https://github.com/coldsofttech/equiCast/issues/new"
    assert (ISSUE_LABEL, REPORT_TEMPLATE) == ("ticker-missing", "ticker.md.tmpl")
    assert MAX_REQUEST_SYMBOL == 50


def test_the_shipped_seed_is_a_valid_empty_list() -> None:
    assert SEED_FILE.is_file()
    assert CommunityTickers(Path("nope.json")).items() == []


def test_the_key_of_the_list() -> None:
    assert CommunityTickers.KEY == "listings"


def test_the_cache_path(app_data: Path) -> None:
    assert _community_cache_path() == (
        app_data / "ColdSoft Technologies" / "equiCast" / "Config" / "tickers.json"
    )


def test_the_defaults_are_used_without_arguments(app_data: Path) -> None:
    community = CommunityTickers(seed_path=Path("none.json"))
    assert community._path == _community_cache_path()
    assert community._url == COMMUNITY_URL


# --- parse --------------------------------------------------------------------------------------


def test_an_entry_is_normalized(tmp_path: Path) -> None:
    [item] = make(tmp_path).parse(
        [
            {
                "symbol": " aapl ",
                "name": " Apple ",
                "type": "equity",
                "exchange": " NMS ",
                "region": "US",
                "currency": "usd",
            }
        ]
    )
    assert item == {
        "symbol": "AAPL",
        "name": "Apple",
        "type": "EQUITY",
        "exchange": "NMS",
        "region": "us",
        "currency": "USD",
    }


def test_optional_fields_default_to_empty_text(tmp_path: Path) -> None:
    [item] = make(tmp_path).parse([{"symbol": "AAPL", "name": "Apple", "type": "EQUITY"}])
    assert (item["exchange"], item["region"], item["currency"]) == ("", "", "")


@pytest.mark.parametrize(
    "entry",
    [
        {"symbol": "", "name": "n", "type": "EQUITY"},
        {"name": "n", "type": "EQUITY"},
        {"symbol": "X", "name": "n", "type": "WARRANT"},
        {"symbol": "X", "name": "n"},
        {"symbol": "X", "type": "EQUITY"},
        {"symbol": "X", "name": "   ", "type": "EQUITY"},
        "AAPL",
        None,
        5,
        ["AAPL"],
    ],
)
def test_an_incomplete_entry_is_dropped(tmp_path: Path, entry: object) -> None:
    assert make(tmp_path).parse([entry]) == []


@pytest.mark.parametrize(
    "kind", ["EQUITY", "ETF", "MUTUALFUND", "INDEX", "CURRENCY", "FUTURE", "CRYPTOCURRENCY"]
)
def test_every_known_type_is_accepted(tmp_path: Path, kind: str) -> None:
    assert len(make(tmp_path).parse([{"symbol": "X", "name": "n", "type": kind}])) == 1


@pytest.mark.parametrize("raw", [None, {}, {"symbol": "X"}, "text", 5])
def test_anything_but_a_list_gives_nothing(tmp_path: Path, raw: object) -> None:
    assert make(tmp_path).parse(raw) == []


def test_good_entries_survive_bad_ones(tmp_path: Path) -> None:
    result = make(tmp_path).parse([APPLE, "junk", {"symbol": "X"}, {**APPLE, "symbol": "MSFT"}])
    assert [item["symbol"] for item in result] == ["AAPL", "MSFT"]


def test_items_read_the_seed(tmp_path: Path) -> None:
    assert [i["symbol"] for i in make(tmp_path, APPLE).items()] == ["AAPL"]


# --- request_url --------------------------------------------------------------------------------


def test_the_request_points_at_the_issue_form() -> None:
    assert ticker_request_url("VWRL").startswith(ISSUES_URL + "?")


def test_the_request_title_and_label() -> None:
    fields = query(ticker_request_url("vwrl"))
    assert fields["title"] == "[Ticker] VWRL: missing ticker"
    assert fields["labels"] == "ticker-missing"


def test_the_symbol_is_cleaned_and_upper_cased() -> None:
    assert query(ticker_request_url("  vwrl   l  "))["title"] == "[Ticker] VWRL L: missing ticker"


def test_the_body_names_the_symbol_and_type() -> None:
    body = query(ticker_request_url("VWRL", "ETF"))["body"]
    assert "| Symbol searched | VWRL |" in body
    assert "| Type | ETF |" in body


def test_a_missing_type_is_a_dash() -> None:
    assert "| Type | - |" in query(ticker_request_url("VWRL"))["body"]
    assert "| Type | - |" in query(ticker_request_url("VWRL", "   "))["body"]


def test_pipes_cannot_break_the_table() -> None:
    body = query(ticker_request_url("A|B", "Fu|nd  type"))["body"]
    assert "| Symbol searched | A/B |" in body
    assert "| Type | Fu/nd type |" in body


def test_the_body_asks_for_the_missing_details() -> None:
    body = query(ticker_request_url("VWRL"))["body"]
    assert body.count("please add") >= 5
    assert not body.endswith("\n")


@pytest.mark.parametrize("text", ["", "   ", "\t\n", "x" * (MAX_REQUEST_SYMBOL + 1)])
def test_a_symbol_of_the_wrong_length_is_refused(text: str) -> None:
    with pytest.raises(ValidationError, match="between 1 and 50"):
        ticker_request_url(text)


def test_a_symbol_of_exactly_the_limit_is_accepted() -> None:
    assert ticker_request_url("x" * MAX_REQUEST_SYMBOL)


def test_the_length_counts_the_cleaned_symbol() -> None:
    assert ticker_request_url("  " + "x" * MAX_REQUEST_SYMBOL + "  ")


def test_the_request_is_one_line_with_the_body_encoded() -> None:
    url = ticker_request_url("VWRL", "ETF")
    assert "\n" not in url
    assert "#" not in url


# --- apply --------------------------------------------------------------------------------------


def test_apply_gives_the_listings_to_the_screener(tmp_path: Path) -> None:
    make(tmp_path, APPLE).apply()
    found = {listing.symbol: listing for listing in listings._all_listings()}
    assert found["AAPL"].name == "Apple Inc."
    assert found["AAPL"].exchange == "NMS"


def test_apply_replaces_the_earlier_extras(tmp_path: Path) -> None:
    make(tmp_path, APPLE).apply()
    other = CommunityTickers(tmp_path / "c2.json", seed_path=tmp_path / "none.json")
    other.apply()
    assert listings._extra == ()
    assert "AAPL" not in {
        listing.symbol for listing in listings._all_listings() if listing.name == "Apple Inc."
    }


def test_apply_with_nothing_clears_the_extras(tmp_path: Path) -> None:
    make(tmp_path, APPLE).apply()
    make(tmp_path).apply()
    assert listings._extra == ()


def test_a_community_entry_replaces_a_shipped_one(tmp_path: Path) -> None:
    shipped = listings._shipped_listings()[0]
    make(tmp_path, {"symbol": shipped.symbol, "name": "Corrected", "type": "EQUITY"}).apply()
    found = {listing.symbol: listing for listing in listings._all_listings()}
    assert found[shipped.symbol].name == "Corrected"


# --- refresh_and_apply --------------------------------------------------------------------------


def test_refresh_and_apply_applies_a_new_list(tmp_path: Path, server: Server) -> None:
    server.serve({"listings": [APPLE]})
    community = make(tmp_path)
    assert community.refresh_and_apply() is True
    assert "AAPL" in {listing.symbol for listing in listings._all_listings()}
    assert (
        json.loads((tmp_path / "cache.json").read_text("utf-8"))["listings"][0]["symbol"] == "AAPL"
    )


def test_refresh_and_apply_applies_nothing_on_failure(tmp_path: Path, server: Server) -> None:
    server.error = OSError("offline")
    community = make(tmp_path, APPLE)
    assert community.refresh_and_apply() is False
    assert listings._extra == ()


def test_the_module_exposes_its_helpers() -> None:
    assert module.ticker_request_url is ticker_request_url
