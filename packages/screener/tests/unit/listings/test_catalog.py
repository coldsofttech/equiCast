from pathlib import Path

import pytest

from equicast_screener import _listings
from equicast_screener._listings import _catalog
from equicast_screener._models import Listing

from .conftest import _bundled


def test_the_package_describes_itself() -> None:
    assert _listings.__doc__


def test_every_kind_equicast_knows_is_listed() -> None:
    assert {
        "EQUITY",
        "ETF",
        "MUTUALFUND",
        "INDEX",
        "CURRENCY",
        "FUTURE",
        "CRYPTOCURRENCY",
    } == _catalog._INSTRUMENT_TYPES


def test_the_shipped_files_are_beside_the_catalog() -> None:
    assert Path(_catalog.__file__).parent == _catalog._BUNDLED_DIRECTORY


def test_a_listing_is_normalized() -> None:
    entry = {
        "symbol": " aapl ",
        "name": " Apple Inc. ",
        "type": "equity",
        "exchange": " NMS ",
        "region": "US",
        "currency": "usd",
    }

    assert _catalog._valid_listing(entry) == Listing(
        "AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD"
    )


def test_a_listing_needs_only_a_symbol_and_a_type() -> None:
    assert _catalog._valid_listing({"symbol": "x", "type": "etf"}) == Listing(
        "X", "", "ETF", "", "", ""
    )


@pytest.mark.parametrize(
    "entry",
    [
        None,
        "AAPL",
        ["AAPL", "EQUITY"],
        {},
        {"type": "EQUITY"},
        {"symbol": "", "type": "EQUITY"},
        {"symbol": "   ", "type": "EQUITY"},
        {"symbol": "AAPL"},
        {"symbol": "AAPL", "type": "BOND"},
        {"symbol": "AAPL", "type": None},
    ],
)
def test_an_incomplete_or_unknown_entry_is_refused(entry: object) -> None:
    assert _catalog._valid_listing(entry) is None


def test_values_that_are_not_text_are_read_as_text() -> None:
    listing = _catalog._valid_listing({"symbol": 7203, "type": "equity", "name": 5})

    assert listing == Listing("7203", "5", "EQUITY")


def test_shipped_listings_are_read_from_every_region_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(
        tmp_path,
        monkeypatch,
        {
            "us/stocks.toml": 'region = "us"\ntype = "EQUITY"\nsymbols = ["AAPL", "MSFT"]\n',
            "uk/etfs.toml": 'region = "gb"\ntype = "ETF"\nsymbols = ["VWRL.L"]\n',
        },
    )

    found = _catalog._shipped_listings()

    assert found == (
        Listing("VWRL.L", "", "ETF", "", "gb", ""),
        Listing("AAPL", "", "EQUITY", "", "us", ""),
        Listing("MSFT", "", "EQUITY", "", "us", ""),
    )


def test_a_file_spanning_countries_gives_each_group_its_own_region(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    text = (
        'region = "europe"\ntype = "EQUITY"\nsymbols = ["SHARED"]\n\n'
        '[[group]]\nregion = "de"\nsymbols = ["SAP.DE"]\n\n'
        '[[group]]\nregion = "fr"\nsymbols = ["MC.PA", "OR.PA"]\n'
    )
    _bundled(tmp_path, monkeypatch, {"europe/stocks.toml": text})

    regions = {item.symbol: item.region for item in _catalog._shipped_listings()}

    assert regions == {"SHARED": "europe", "SAP.DE": "de", "MC.PA": "fr", "OR.PA": "fr"}


def test_an_invalid_entry_in_a_file_is_skipped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(
        tmp_path,
        monkeypatch,
        {
            "us/stocks.toml": 'region = "us"\ntype = "EQUITY"\nsymbols = ["AAPL", "", "MSFT"]\n',
            "us/odd.toml": 'region = "us"\ntype = "BOND"\nsymbols = ["X"]\n',
        },
    )

    assert [item.symbol for item in _catalog._shipped_listings()] == ["AAPL", "MSFT"]


def test_a_file_without_symbols_adds_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(tmp_path, monkeypatch, {"us/stocks.toml": 'region = "us"\ntype = "EQUITY"\n'})

    assert _catalog._shipped_listings() == ()


def test_files_outside_a_region_folder_are_ignored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(
        tmp_path,
        monkeypatch,
        {"loose.toml": 'region = "us"\ntype = "EQUITY"\nsymbols = ["X"]\n'},
    )

    assert _catalog._shipped_listings() == ()


def test_the_shipped_files_load_and_are_all_valid() -> None:
    found = _catalog._shipped_listings()

    assert found
    assert all(item.symbol and item.instrument_type in _catalog._INSTRUMENT_TYPES for item in found)
