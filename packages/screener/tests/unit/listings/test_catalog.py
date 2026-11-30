from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast_screener import listings
from equicast_screener.listings import catalog
from equicast_screener.models import Listing


@pytest.fixture(autouse=True)
def _no_extra_listings() -> Iterator[None]:
    catalog.set_extra([])
    yield
    catalog.set_extra([])


def _bundled(directory: Path, monkeypatch: pytest.MonkeyPatch, files: dict[str, str]) -> None:
    """Point the catalog at a folder holding the given ``folder/file.toml`` files."""
    for name, text in files.items():
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(catalog, "BUNDLED_DIRECTORY", directory)


def test_the_package_describes_itself() -> None:
    assert listings.__doc__


def test_every_kind_equicast_knows_is_listed() -> None:
    assert {
        "EQUITY",
        "ETF",
        "MUTUALFUND",
        "INDEX",
        "CURRENCY",
        "FUTURE",
        "CRYPTOCURRENCY",
    } == catalog.INSTRUMENT_TYPES


def test_the_shipped_files_are_beside_the_catalog() -> None:
    assert Path(catalog.__file__).parent == catalog.BUNDLED_DIRECTORY


def test_a_listing_is_normalized() -> None:
    entry = {
        "symbol": " aapl ",
        "name": " Apple Inc. ",
        "type": "equity",
        "exchange": " NMS ",
        "region": "US",
        "currency": "usd",
    }

    assert catalog.valid_listing(entry) == Listing(
        "AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD"
    )


def test_a_listing_needs_only_a_symbol_and_a_type() -> None:
    assert catalog.valid_listing({"symbol": "x", "type": "etf"}) == Listing(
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
    assert catalog.valid_listing(entry) is None


def test_values_that_are_not_text_are_read_as_text() -> None:
    listing = catalog.valid_listing({"symbol": 7203, "type": "equity", "name": 5})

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

    found = catalog.shipped_listings()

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

    regions = {item.symbol: item.region for item in catalog.shipped_listings()}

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

    assert [item.symbol for item in catalog.shipped_listings()] == ["AAPL", "MSFT"]


def test_a_file_without_symbols_adds_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(tmp_path, monkeypatch, {"us/stocks.toml": 'region = "us"\ntype = "EQUITY"\n'})

    assert catalog.shipped_listings() == ()


def test_files_outside_a_region_folder_are_ignored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(
        tmp_path,
        monkeypatch,
        {"loose.toml": 'region = "us"\ntype = "EQUITY"\nsymbols = ["X"]\n'},
    )

    assert catalog.shipped_listings() == ()


def test_the_shipped_files_load_and_are_all_valid() -> None:
    found = catalog.shipped_listings()

    assert found
    assert all(item.symbol and item.instrument_type in catalog.INSTRUMENT_TYPES for item in found)


def test_all_listings_has_one_listing_per_symbol(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(
        tmp_path,
        monkeypatch,
        {
            "us/stocks.toml": 'region = "us"\ntype = "EQUITY"\nsymbols = ["AAPL", "AAPL"]\n',
            "uk/stocks.toml": 'region = "gb"\ntype = "EQUITY"\nsymbols = ["AAPL"]\n',
        },
    )

    symbols = [item.symbol for item in catalog.all_listings()]

    assert symbols == ["AAPL"]


def test_an_added_listing_is_included(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _bundled(
        tmp_path,
        monkeypatch,
        {"us/stocks.toml": 'region = "us"\ntype = "EQUITY"\nsymbols = ["AAPL"]\n'},
    )

    catalog.set_extra([Listing("ZZZZ", "New Co", "EQUITY")])

    assert [item.symbol for item in catalog.all_listings()] == ["AAPL", "ZZZZ"]


def test_an_added_listing_replaces_the_shipped_one_with_the_same_symbol(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(
        tmp_path,
        monkeypatch,
        {"us/stocks.toml": 'region = "us"\ntype = "EQUITY"\nsymbols = ["AAPL"]\n'},
    )
    fixed = Listing("AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD")

    catalog.set_extra([fixed])

    assert catalog.all_listings() == (fixed,)


def test_setting_extras_again_replaces_the_earlier_ones(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(tmp_path, monkeypatch, {})
    catalog.set_extra([Listing("ONE", "", "EQUITY")])

    catalog.set_extra([Listing("TWO", "", "EQUITY")])

    assert [item.symbol for item in catalog.all_listings()] == ["TWO"]


def test_the_merged_list_is_built_once_until_the_extras_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(tmp_path, monkeypatch, {})

    first = catalog.all_listings()

    assert catalog.all_listings() is first
    catalog.set_extra([Listing("NEW", "", "EQUITY")])
    assert catalog.all_listings() is not first


def test_any_iterable_of_extras_is_accepted() -> None:
    catalog.set_extra(Listing(symbol, "", "EQUITY") for symbol in ("A", "B"))

    assert {item.symbol for item in catalog.all_listings()} >= {"A", "B"}


def test_the_lock_is_one_shared_lock() -> None:
    lock = catalog._lock()

    assert lock is catalog._lock()
    assert hasattr(lock, "acquire")
