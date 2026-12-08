import time
from typing import Any

import pytest
from equicast_market import FundFacts, Snapshot

from equicast_screener import Listing, ScreenerStore, ScreenFilter

from .conftest import make_sync

DAY = 86_400


def _found(store: ScreenerStore, instrument_type: str, **filters: Any) -> set[str]:
    page = store.query(ScreenFilter(instrument_type=instrument_type, **filters))
    return {row.symbol for row in page.rows}


@pytest.mark.parametrize("instrument_type", ["ETF", "MUTUALFUND"])
def test_fund_facts_reach_the_fund_filters(store: ScreenerStore, instrument_type: str) -> None:
    facts = {
        "OLD": FundFacts("Vanguard", "Large Blend", 0.05, time.time() - 20 * 365 * DAY, 0.9),
        "NEW": FundFacts("Other", "Technology", 0.75, time.time() - 30 * DAY, 1.4),
    }
    listings = [Listing(s, s, instrument_type, "PCX", "us", "USD") for s in facts]
    quotes = [Snapshot(s, price=10.0, currency="USD") for s in facts]

    assert make_sync(store, listings, quotes, fund_facts=facts.__getitem__).run() is True

    assert store.families(instrument_type) == [("Other", 1), ("Vanguard", 1)]
    assert dict(store.categories(instrument_type)) == {"Large Blend": 1, "Technology": 1}
    for filters in (
        {"fund_family": "Vanguard"},
        {"fund_category": "Large Blend"},
        {"expense_ratio_max": 0.1},
        {"fund_age_min": 5},
        {"beta_max": 1.0},
    ):
        assert _found(store, instrument_type, **filters) == {"OLD"}, filters


def test_crypto_figures_reach_the_crypto_filters(store: ScreenerStore) -> None:
    listings = [Listing(s, s, "CRYPTOCURRENCY", currency="USD") for s in ("BTC-USD", "TINY-USD")]
    quotes = [
        Snapshot("BTC-USD", price=1.0, volume_24h=1e9, circulating_supply=2e7, currency="USD"),
        Snapshot("TINY-USD", price=1.0, volume_24h=10.0, circulating_supply=100.0, currency="USD"),
    ]

    make_sync(store, listings, quotes).run()

    assert _found(store, "CRYPTOCURRENCY", volume_24h_min=1e6) == {"BTC-USD"}
    assert _found(store, "CRYPTOCURRENCY", circulating_supply_min=1e6) == {"BTC-USD"}


def test_currency_pairs_filter_by_either_side(store: ScreenerStore) -> None:
    symbols = ("EURUSD=X", "EURGBP=X", "GBPUSD=X")
    listings = [Listing(s, s, "CURRENCY") for s in symbols]

    make_sync(store, listings, [Snapshot(s, price=1.0) for s in symbols]).run()

    assert _found(store, "CURRENCY", base_currency="EUR") == {"EURUSD=X", "EURGBP=X"}
    assert _found(store, "CURRENCY", quote_currency="USD") == {"EURUSD=X", "GBPUSD=X"}


def test_futures_filter_by_expiry_and_open_interest(store: ScreenerStore) -> None:
    listings = [Listing(s, s, "FUTURE", currency="USD") for s in ("NEAR", "FAR")]
    quotes = [
        Snapshot("NEAR", price=1.0, expiry=time.time() + 10 * DAY, open_interest=5000.0),
        Snapshot("FAR", price=1.0, expiry=time.time() + 400 * DAY, open_interest=10.0),
    ]

    make_sync(store, listings, quotes).run()

    assert _found(store, "FUTURE", expires_within_days=30) == {"NEAR"}
    assert _found(store, "FUTURE", open_interest_min=100) == {"NEAR"}
