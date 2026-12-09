import pytest

from equicast.errors import ScreenerError
from equicast.market import Snapshot
from equicast.screener import ScreenerStore, ScreenFilter

from .conftest import APPLE, DAY, NOON, QUOTES, Clock, Fake, _sync


def test_fresh_rows_are_not_fetched_again_unless_forced(store: ScreenerStore) -> None:
    fake = Fake()
    sync = _sync(store, fake)
    sync.run()
    fake.batches.clear()

    sync.run()
    assert [s for batch in fake.batches for s in batch if s != "GBPUSD=X"] == []

    sync.run(force=True)
    assert "AAPL" in [s for batch in fake.batches for s in batch]


@pytest.mark.parametrize(
    ("mode", "last", "now", "due"),
    [
        ("daily", None, NOON, True),
        ("daily", NOON - 3600, NOON, False),
        ("daily", NOON - DAY, NOON, True),
        ("weekly", NOON - 3 * DAY, NOON, False),
        ("weekly", NOON - 7 * DAY, NOON, True),
        ("manual", None, NOON, False),
        ("manual", NOON - 30 * DAY, NOON, False),
    ],
)
def test_when_a_refresh_is_due(
    store: ScreenerStore, mode: str, last: float | None, now: float, due: bool
) -> None:
    sync = _sync(store, Fake(), Clock(now))
    sync.set_refresh_mode(mode)
    if last is not None:
        store._set_meta("last_completed", str(last))

    assert sync.is_due() is due


def test_the_refresh_mode_defaults_to_daily_and_rejects_unknown_ones(store: ScreenerStore) -> None:
    sync = _sync(store, Fake())
    assert sync.refresh_mode == "daily"

    with pytest.raises(ScreenerError):
        sync.set_refresh_mode("hourly")


def test_the_price_is_stored_daily_but_the_other_figures_only_when_a_week_old(
    store: ScreenerStore,
) -> None:
    store._sync_listings([APPLE])
    first = Snapshot("AAPL", currency="USD", price=200.0, market_cap=3e12, pe_ratio=30.0)
    later = Snapshot("AAPL", currency="USD", price=210.0, market_cap=3.2e12, pe_ratio=32.0)
    store._apply(["AAPL"], [first], {"USD": 1.0}, NOON, NOON - 7 * DAY)

    store._apply(["AAPL"], [later], {"USD": 1.0}, NOON + DAY, NOON - 6 * DAY)
    row = store.query(ScreenFilter()).rows[0]
    assert (row.price, row.market_cap_usd, row.pe_ratio) == (210.0, 3e12, 30.0)

    store._apply(["AAPL"], [later], {"USD": 1.0}, NOON + 8 * DAY, NOON + DAY)
    row = store.query(ScreenFilter()).rows[0]
    assert (row.price, row.market_cap_usd, row.pe_ratio) == (210.0, 3.2e12, 32.0)


def test_growth_and_websites_are_looked_up_again_only_when_old(store: ScreenerStore) -> None:
    store._sync_listings([APPLE])
    store._apply(["AAPL"], [QUOTES["AAPL"]], {"USD": 1.0}, NOON)
    assert [(i.symbol, i.website, i.growth) for i in store._lookups_due(NOON, NOON)] == [
        ("AAPL", True, True)
    ]

    store._set_cagr("AAPL", 12.5, NOON)
    store._set_website("AAPL", "https://www.apple.com", NOON)
    store._set_fund_facts("AAPL", "", "", None, None, NOON)

    assert store._lookups_due(NOON - DAY, NOON - DAY) == []
    assert store._has_pending_lookups() is False
    website_due = store._lookups_due(NOON + DAY, NOON - DAY)
    growth_due = store._lookups_due(NOON - DAY, NOON + DAY)
    assert [(i.website, i.growth) for i in website_due] == [(True, False)]
    assert [(i.website, i.growth) for i in growth_due] == [(False, True)]
    assert store.query(ScreenFilter(cagr_min=10)).total == 1
    assert store.query(ScreenFilter(cagr_min=15)).total == 0


def test_a_securitys_website_is_kept_once_looked_up(store: ScreenerStore) -> None:
    store._sync_listings([APPLE])
    store._apply(["AAPL"], [QUOTES["AAPL"]], {"USD": 1.0}, NOON)
    assert store.query(ScreenFilter()).rows[0].website == ""

    store._set_website("AAPL", "https://www.apple.com", NOON)

    assert store.query(ScreenFilter()).rows[0].website == "https://www.apple.com"


def test_the_vendors_name_exchange_and_currency_win_and_are_refreshed_monthly(
    store: ScreenerStore,
) -> None:
    store._sync_listings([APPLE])
    moved = Snapshot("AAPL", name="Apple Inc", exchange="NYQ", currency="USD", price=1.0)
    store._apply(["AAPL"], [moved], {"USD": 1.0}, NOON, None, NOON - 30 * DAY)

    store._sync_listings([APPLE])  # the shipped listing no longer overrides the vendor
    row = store.query(ScreenFilter()).rows[0]
    assert (row.name, row.exchange) == ("Apple Inc", "NYQ")

    renamed = Snapshot("AAPL", name="Apple", exchange="NMS", currency="USD", price=1.0)
    store._apply(["AAPL"], [renamed], {"USD": 1.0}, NOON + DAY, None, NOON - 29 * DAY)
    row = store.query(ScreenFilter()).rows[0]
    assert (row.name, row.exchange) == ("Apple Inc", "NYQ")

    store._apply(["AAPL"], [renamed], {"USD": 1.0}, NOON + 31 * DAY, None, NOON + DAY)
    row = store.query(ScreenFilter()).rows[0]
    assert (row.name, row.exchange) == ("Apple", "NMS")
