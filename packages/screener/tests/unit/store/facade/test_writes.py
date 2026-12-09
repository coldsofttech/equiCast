import pytest

from equicast_screener._models import Listing, ScreenFilter, _Lookup
from equicast_screener._store import ScreenerStore


def test_sync_listings_returns_how_many_are_stored(store: ScreenerStore) -> None:
    assert store._sync_listings([Listing("A", "A", "EQUITY"), Listing("B", "B", "ETF")]) == 2


def test_currencies_and_conversion(stocked: ScreenerStore) -> None:
    assert stocked._currencies() == {"USD"}
    assert stocked._unconverted_currencies() == set()

    stocked._convert_missing({"USD": 1.0})

    assert stocked._unconverted_currencies() == set()


def test_mark_primary_returns_how_many_copies_there_are(stocked: ScreenerStore) -> None:
    assert stocked._mark_primary({"USD": 1.0}) == 0


def test_lookups_are_due_until_done(stocked: ScreenerStore) -> None:
    assert stocked._has_pending_lookups() is True
    due = stocked._lookups_due(50.0, 50.0)
    assert _Lookup("MSFT", website=True, growth=True, sized=True, fund=True) in due

    for symbol in ("AAPL", "MSFT", "SPY"):
        stocked._set_website(symbol, f"https://{symbol}.example", 150.0)
        stocked._set_cagr(symbol, 10.0, 150.0, trend=[1.0, 2.0])
    stocked._set_fund_facts("SPY", "State Street", "Large Blend", 0.09, 7.0e8, 150.0)
    stocked._set_fund_facts("AAPL", "", "", None, None, 150.0, beta=1.2)
    stocked._set_fund_facts("MSFT", "", "", None, None, 150.0, beta=0.9)

    assert stocked._has_pending_lookups() is False
    assert stocked._lookups_due(100.0, 100.0) == []
    assert stocked.query(ScreenFilter()).rows[0].trend == (1.0, 2.0)


def test_a_chart_comes_back_with_its_shape(stocked: ScreenerStore) -> None:
    year = [100.0 + (week * 7) % 13 for week in range(52)]
    stocked._set_cagr("AAPL", 10.0, 150.0, trend=year)

    rows = {row.symbol: row for row in stocked.query(ScreenFilter()).rows}

    assert rows["AAPL"].trend == pytest.approx(year, abs=1e-3)
    assert rows["MSFT"].trend == ()


def test_shorten_growth_leaves_a_store_without_long_growth_alone(stocked: ScreenerStore) -> None:
    before = stocked._growth_count()

    stocked.shorten_growth(1)

    assert stocked._growth_count() == before
