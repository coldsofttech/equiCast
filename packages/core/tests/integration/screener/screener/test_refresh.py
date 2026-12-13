import pytest

from equicast.screener import Listing, ScreenerStore, ScreenFilter
from equicast.screener._sync import _settings as sync_settings

from .conftest import APPLE, DAY, LISTINGS, Clock, Fake, _sync


def test_a_refresh_stores_the_figures_and_converts_market_caps_to_dollars(
    store: ScreenerStore,
) -> None:
    assert _sync(store, Fake()).run() is True

    page = store.query(ScreenFilter(instrument_type="EQUITY", sort="market_cap"))
    assert [row.symbol for row in page.rows] == ["AAPL", "SHEL.L"]
    # The pound's rate converts the pence-quoted listing's market cap, which is in pounds.
    assert page.rows[1].market_cap_usd == pytest.approx(1.6e11 * 1.25)


def test_a_symbol_the_vendor_does_not_know_is_hidden_and_not_retried_at_once(
    store: ScreenerStore,
) -> None:
    clock = Clock()
    fake = Fake()
    sync = _sync(store, fake, clock)
    sync.run()
    assert "GHOST" not in [row.symbol for row in store.query(ScreenFilter()).rows]

    clock.now += DAY + 1
    fake.batches.clear()
    sync.run()

    fetched = [symbol for batch in fake.batches for symbol in batch]
    assert "GHOST" not in fetched
    assert "AAPL" in fetched


def test_a_refresh_works_in_batches(store: ScreenerStore, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sync_settings, "BATCH_SIZE", 2)
    fake = Fake()

    _sync(store, fake).run()

    sizes = [len(batch) for batch in fake.batches if "GBPUSD=X" not in batch]
    assert sizes == [2, 2, 1]


def test_a_failed_refresh_reports_it_and_keeps_what_was_stored(store: ScreenerStore) -> None:
    good = _sync(store, Fake())
    good.run()
    broken = _sync(store, Fake(fail=True))

    assert broken.run(force=True) is False

    status = broken.status()
    assert (status.state, status.error) == ("failed", "offline")
    assert store.query(ScreenFilter()).total == 2


def test_listings_no_longer_shipped_are_removed_and_new_ones_added(store: ScreenerStore) -> None:
    store._sync_listings(LISTINGS)
    assert (
        store._sync_listings([APPLE, Listing("NEW", "New Co", "EQUITY", "NMS", "us", "USD")]) == 2
    )
    assert {row.symbol for row in store.search("", 5)} == set()
    assert [row.symbol for row in store.search("new", 5)] == ["NEW"]
