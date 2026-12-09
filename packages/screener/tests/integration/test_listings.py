from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast_screener import Listing
from equicast_screener._listings import _catalog


@pytest.fixture(autouse=True)
def _no_extra_listings() -> Iterator[None]:
    _catalog.set_extra_listings([])
    yield
    _catalog.set_extra_listings([])


def test_a_valid_listing_is_normalized() -> None:
    listing = _catalog.valid_listing(
        {"symbol": " vwrl.l ", "name": "Vanguard", "type": "etf", "region": "GB", "currency": "gbp"}
    )

    assert listing == Listing("VWRL.L", "Vanguard", "ETF", "", "gb", "GBP")


@pytest.mark.parametrize(
    "entry",
    [
        None,
        "VWRL.L",
        {"name": "No symbol", "type": "ETF"},
        {"symbol": "X", "name": "No type"},
        {"symbol": "X", "name": "Unknown type", "type": "BOND"},
    ],
)
def test_an_invalid_listing_is_refused(entry: object) -> None:
    assert _catalog.valid_listing(entry) is None


def test_a_listing_needs_only_a_symbol_and_a_type() -> None:
    assert _catalog.valid_listing({"symbol": "x", "type": "ETF"}) == Listing("X", "", "ETF")


def test_the_shipped_listings_are_all_valid_and_cover_every_type() -> None:
    shipped = _catalog._shipped_listings()

    assert len(shipped) > 20_000
    assert {item.instrument_type for item in shipped} == _catalog._INSTRUMENT_TYPES
    assert all(item.symbol == item.symbol.upper() for item in shipped)
    assert not any(item.name or item.exchange or item.currency for item in shipped)


def test_indexes_and_futures_are_by_country_and_currencies_and_crypto_are_global() -> None:
    by_type: dict[str, set[str]] = {}
    for item in _catalog._shipped_listings():
        by_type.setdefault(item.instrument_type, set()).add(item.region)

    assert "global" not in by_type["INDEX"]
    assert {"us", "gb"} <= by_type["INDEX"]
    assert by_type["FUTURE"] <= {"us", "gb"}
    assert by_type["CURRENCY"] == {"global"}
    assert by_type["CRYPTOCURRENCY"] == {"global"}


def test_a_file_lists_symbols_and_a_group_can_name_its_own_region(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "europe"
    folder.mkdir()
    (folder / "stocks.toml").write_text(
        'region = "europe"\n'
        'type = "EQUITY"\n'
        'symbols = ["ASML"]\n'
        "[[group]]\n"
        'region = "de"\n'
        'symbols = ["SAP.DE", "bmw.de"]\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(_catalog, "_BUNDLED_DIRECTORY", tmp_path)

    found = _catalog._shipped_listings()

    assert found == (
        Listing("ASML", "", "EQUITY", "", "europe", ""),
        Listing("SAP.DE", "", "EQUITY", "", "de", ""),
        Listing("BMW.DE", "", "EQUITY", "", "de", ""),
    )


def test_an_added_listing_replaces_the_shipped_one_with_the_same_symbol() -> None:
    shipped = next(item for item in _catalog._all_listings() if item.symbol == "AAPL")
    fixed = Listing("AAPL", "Apple (corrected)", "EQUITY", "NMS", "us", "USD")

    _catalog.set_extra_listings([fixed, Listing("ZZZZ", "New Co", "EQUITY")])

    everything = _catalog._all_listings()
    assert [item.name for item in everything if item.symbol == "AAPL"] == ["Apple (corrected)"]
    assert any(item.symbol == "ZZZZ" for item in everything)
    assert shipped.name != "Apple (corrected)"


def test_every_symbol_appears_once_in_all_listings() -> None:
    symbols = [item.symbol for item in _catalog._all_listings()]

    assert len(symbols) == len(set(symbols))
