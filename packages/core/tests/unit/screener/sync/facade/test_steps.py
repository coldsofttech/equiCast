import pytest

from equicast.market import Snapshot
from equicast.screener import ScreenerStore, ScreenerSync, ScreenFilter
from equicast.screener._models import Listing, Scope, ScopeRule
from equicast.screener._sync import _settings

from ..conftest import NOON, Clock, Vendor, _sync


def test_a_refresh_fetches_every_listing(store: ScreenerStore, clock: Clock) -> None:
    vendor = Vendor()
    sync = _sync(store, clock, vendor)

    assert sync.run() is True

    fetched = {symbol for batch in vendor.batches for symbol in batch}
    assert fetched == {"AAPL", "MSFT", "NVDA"}
    status = sync.status()
    assert (status.state, status.done, status.total, status.ready) == ("idle", 3, 3, 3)
    assert status.last_completed == NOON
    assert len(store.query(ScreenFilter()).rows) == 3


def test_batches_follow_the_configured_size(
    store: ScreenerStore, clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(_settings, "BATCH_SIZE", 2)
    vendor = Vendor()

    _sync(store, clock, vendor).run()

    assert [len(batch) for batch in vendor.batches] == [2, 1]


def test_a_second_refresh_leaves_fresh_rows_unless_forced(
    store: ScreenerStore, clock: Clock
) -> None:
    vendor = Vendor()
    sync = _sync(store, clock, vendor)
    sync.run()
    vendor.batches.clear()

    sync.run()
    assert vendor.batches == []

    sync.run(force=True)
    assert {s for batch in vendor.batches for s in batch} == {"AAPL", "MSFT", "NVDA"}


def test_other_currencies_are_converted_with_the_vendors_rate(
    store: ScreenerStore, clock: Clock
) -> None:
    listings = [Listing("SAP", "SAP", "EQUITY", "XETRA", "de", "EUR")]

    def vendor(symbols: list[str]) -> list[Snapshot]:
        return [
            Snapshot("EURUSD=X", price=1.5)
            if s == "EURUSD=X"
            else Snapshot(s, price=10.0, market_cap=1e9, currency="EUR")
            for s in symbols
        ]

    sync = ScreenerSync(store, vendor, listings=lambda: listings, clock=clock)
    sync.run()

    assert store.query(ScreenFilter()).rows[0].market_cap_usd == 1.5e9


def test_lookups_run_after_the_prices_when_a_source_is_given(
    store: ScreenerStore, clock: Clock
) -> None:
    sync = _sync(store, clock, website=lambda symbol: f"https://{symbol.lower()}.example")

    assert sync.run() is True

    websites = {row.symbol: row.website for row in store.query(ScreenFilter()).rows}
    assert websites["AAPL"] == "https://aapl.example"


def test_the_phase_is_prices_until_lookups_begin(store: ScreenerStore, clock: Clock) -> None:
    sync = _sync(store, clock)

    assert sync.status().phase == "prices"
    sync._begin_profiles(10, 4)
    status = sync.status()
    assert (status.phase, status.total, status.done) == ("profiles", 10, 4)
    sync._advance()
    assert sync.status().done == 5


def test_only_the_securities_in_scope_are_looked_up(store: ScreenerStore, clock: Clock) -> None:
    looked_up: list[str] = []

    def website(symbol: str) -> str:
        looked_up.append(symbol)
        return "https://x.example"

    sync = _sync(
        store,
        clock,
        website=website,
        scope=lambda: Scope(rules=(ScopeRule("tickers", ("MSFT",)),)),
    )

    assert sync.run() is True

    assert looked_up == ["MSFT"]
    assert sync.status().total == 1
