"""The sync fetches each symbol's details, profile and icon into their own tables."""

import time
from pathlib import Path
from typing import Any, cast

import pytest

from equicast.market import MarketSync, Snapshot
from equicast.market._db import _MarketDatabase
from equicast.market._info import _InfoStore
from equicast.market._models import CompanyProfile, InstrumentDetails
from equicast.market._provider import MarketDataProvider
from equicast.market._settings import CacheTtls
from equicast.market._store import _MarketStore
from equicast.market._sync._datasets import _fetch_icon, _save_info


class _Vendor:
    """Two symbols share a website; a third has none."""

    def __init__(self) -> None:
        self.icons: list[str] = []
        self.details_calls: list[str] = []

    def snapshots(self, symbols: list[str]) -> Any:
        return [Snapshot(s, price=10.0, currency="USD") for s in symbols]

    def recent_history(self, symbol: str, years: int) -> Any:
        return []

    history = recent_history

    def intraday(self, symbol: str, interval: str) -> Any:
        from equicast.market import IntradaySeries

        return IntradaySeries([])

    def details(self, symbol: str) -> Any:
        self.details_calls.append(symbol)
        site = "" if symbol == "NOSITE" else "https://www.google.com"
        return InstrumentDetails(symbol, f"{symbol} Inc.", website=site)

    def profile(self, symbol: str) -> Any:
        site = "" if symbol == "NOSITE" else "https://www.google.com"
        return CompanyProfile(sector="Tech", website=site)

    def icon(self, website: str) -> Any:
        self.icons.append(website)
        return b"png"

    def fundamentals(self, symbol: str) -> Any:
        return None

    events = dividends = news = fundamentals


@pytest.fixture
def store(tmp_path: Path) -> _MarketStore:
    return _MarketStore(_MarketDatabase(tmp_path / "market" / "market.db"))


def _run(sync: MarketSync) -> None:
    sync.start()
    while sync.status().state == "running":
        time.sleep(0.02)


def test_a_run_fills_the_instrument_profile_and_icon_tables(store: _MarketStore) -> None:
    vendor = _Vendor()
    _run(MarketSync(store, vendor, lambda: ["GOOG", "GOOGL", "NOSITE"]))
    info = _InfoStore(store._database, CacheTtls())
    details, profile = info._instruments._get("GOOG"), info._profiles._get("GOOGL")
    assert details is not None
    assert profile is not None
    assert details[0].name == "GOOG Inc."
    assert profile[0].sector == "Tech"
    assert info._icons._get("www.google.com") == (b"png", True)


def test_symbols_on_one_domain_fetch_its_icon_once(store: _MarketStore) -> None:
    vendor = _Vendor()
    _run(MarketSync(store, vendor, lambda: ["GOOG", "GOOGL"]))
    assert vendor.icons == ["https://www.google.com"]


def test_a_symbol_without_a_website_asks_for_no_icon(store: _MarketStore) -> None:
    vendor = _Vendor()
    _run(MarketSync(store, vendor, lambda: ["NOSITE"]))
    assert vendor.icons == []


def test_the_icon_step_asks_for_the_details_when_the_website_is_not_yet_known(
    store: _MarketStore,
) -> None:
    vendor = _Vendor()
    result = _fetch_icon(cast("MarketDataProvider", vendor), "GOOG", store)
    assert result[0] == "www.google.com"
    assert result[1] == b"png"
    assert vendor.details_calls == ["GOOG"]
    _save_info(store, "GOOG", "icon", result)
    info = _InfoStore(store._database, CacheTtls())
    details = info._instruments._get("GOOG")
    assert details is not None
    assert details[0].website == "https://www.google.com"
    assert info._icons._get("www.google.com") == (b"png", True)


def test_the_icon_step_does_nothing_when_the_domain_has_a_fresh_icon(store: _MarketStore) -> None:
    vendor = _Vendor()
    _InfoStore(store._database, CacheTtls())._icons._put("www.google.com", b"old")
    _InfoStore(store._database, CacheTtls())._instruments._put(
        "GOOG", InstrumentDetails("GOOG", website="https://www.google.com")
    )
    assert _fetch_icon(cast("MarketDataProvider", vendor), "GOOG", store) is None
    assert vendor.icons == []
