from collections.abc import Iterator
from pathlib import Path

import pytest

from equicast_screener import Listing
from equicast_screener.listings import catalog


@pytest.fixture(autouse=True)
def _no_extra_listings() -> Iterator[None]:
    catalog.set_extra([])
    yield
    catalog.set_extra([])


def test_a_valid_listing_is_normalized() -> None:
    listing = catalog.valid_listing(
        {"symbol": " vwrl.l ", "name": "Vanguard", "type": "etf", "region": "GB", "currency": "gbp"}
    )

    assert listing == Listing("VWRL.L", "Vanguard", "ETF", "", "gb", "GBP")


@pytest.mark.parametrize(
    "entry",
    [
        None,
        "VWRL.L",
        {"name": "No symbol", "type": "ETF"},
        {"symbol": "X", "type": "ETF"},
        {"symbol": "X", "name": "No type"},
        {"symbol": "X", "name": "Unknown type", "type": "BOND"},
    ],
)
def test_an_invalid_listing_is_refused(entry: object) -> None:
    assert catalog.valid_listing(entry) is None


def test_the_shipped_listings_are_all_valid_and_cover_every_type() -> None:
    shipped = catalog.shipped_listings()

    assert len(shipped) > 20_000
    assert {item.instrument_type for item in shipped} == catalog.INSTRUMENT_TYPES
    assert all(item.name and item.symbol == item.symbol.upper() for item in shipped)


def test_indexes_and_futures_are_by_country_and_currencies_and_crypto_are_global() -> None:
    by_type: dict[str, set[str]] = {}
    for item in catalog.shipped_listings():
        by_type.setdefault(item.instrument_type, set()).add(item.region)

    assert "global" not in by_type["INDEX"]
    assert {"us", "gb"} <= by_type["INDEX"]
    assert by_type["FUTURE"] <= {"us", "gb"}
    assert by_type["CURRENCY"] == {"global"}
    assert by_type["CRYPTOCURRENCY"] == {"global"}


def test_a_group_shares_its_keys_and_a_listing_can_override_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "us"
    folder.mkdir()
    (folder / "stocks.toml").write_text(
        'region = "us"\n'
        'type = "EQUITY"\n'
        "[[group]]\n"
        'exchange = "NMS"\n'
        'currency = "USD"\n'
        "listings = [\n"
        '  { symbol = "AAPL", name = "Apple Inc." },\n'
        '  { symbol = "SPY", name = "SPDR S&P 500", type = "ETF" },\n'
        '  { symbol = "BAD" },\n'
        "]\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(catalog, "BUNDLED_DIRECTORY", tmp_path)

    found = catalog.shipped_listings()

    assert found == (
        Listing("AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD"),
        Listing("SPY", "SPDR S&P 500", "ETF", "NMS", "us", "USD"),
    )


def test_an_added_listing_replaces_the_shipped_one_with_the_same_symbol() -> None:
    shipped = next(item for item in catalog.all_listings() if item.symbol == "AAPL")
    fixed = Listing("AAPL", "Apple (corrected)", "EQUITY", "NMS", "us", "USD")

    catalog.set_extra([fixed, Listing("ZZZZ", "New Co", "EQUITY")])

    everything = catalog.all_listings()
    assert [item.name for item in everything if item.symbol == "AAPL"] == ["Apple (corrected)"]
    assert any(item.symbol == "ZZZZ" for item in everything)
    assert shipped.name != "Apple (corrected)"


def test_every_symbol_appears_once_in_all_listings() -> None:
    symbols = [item.symbol for item in catalog.all_listings()]

    assert len(symbols) == len(set(symbols))
