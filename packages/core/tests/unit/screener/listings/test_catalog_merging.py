from pathlib import Path

import pytest

from equicast.screener._listings import _catalog
from equicast.screener._models import Listing

from .conftest import _bundled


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

    symbols = [item.symbol for item in _catalog._all_listings()]

    assert symbols == ["AAPL"]


def test_an_added_listing_is_included(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _bundled(
        tmp_path,
        monkeypatch,
        {"us/stocks.toml": 'region = "us"\ntype = "EQUITY"\nsymbols = ["AAPL"]\n'},
    )

    _catalog.set_extra_listings([Listing("ZZZZ", "New Co", "EQUITY")])

    assert [item.symbol for item in _catalog._all_listings()] == ["AAPL", "ZZZZ"]


def test_an_added_listing_replaces_the_shipped_one_with_the_same_symbol(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(
        tmp_path,
        monkeypatch,
        {"us/stocks.toml": 'region = "us"\ntype = "EQUITY"\nsymbols = ["AAPL"]\n'},
    )
    fixed = Listing("AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD")

    _catalog.set_extra_listings([fixed])

    assert _catalog._all_listings() == (fixed,)


def test_setting_extras_again_replaces_the_earlier_ones(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(tmp_path, monkeypatch, {})
    _catalog.set_extra_listings([Listing("ONE", "", "EQUITY")])

    _catalog.set_extra_listings([Listing("TWO", "", "EQUITY")])

    assert [item.symbol for item in _catalog._all_listings()] == ["TWO"]


def test_the_merged_list_is_built_once_until_the_extras_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _bundled(tmp_path, monkeypatch, {})

    first = _catalog._all_listings()

    assert _catalog._all_listings() is first
    _catalog.set_extra_listings([Listing("NEW", "", "EQUITY")])
    assert _catalog._all_listings() is not first


def test_any_iterable_of_extras_is_accepted() -> None:
    _catalog.set_extra_listings(Listing(symbol, "", "EQUITY") for symbol in ("A", "B"))

    assert {item.symbol for item in _catalog._all_listings()} >= {"A", "B"}


def test_the_lock_is_one_shared_lock() -> None:
    lock = _catalog._lock()

    assert lock is _catalog._lock()
    assert hasattr(lock, "acquire")
