import pytest

from equicast.errors import ScreenerError
from equicast.market import Snapshot
from equicast.screener import ScreenerStore, ScreenFilter

from .conftest import APPLE, NOON, Fake, _sync


def test_filters_sort_and_pages(store: ScreenerStore) -> None:
    _sync(store, Fake()).run()

    assert store.query(ScreenFilter(region="gb")).total == 1
    assert [r.symbol for r in store.query(ScreenFilter(pe_max=10)).rows] == ["SHEL.L"]
    assert [r.symbol for r in store.query(ScreenFilter(dividend_yield_min=1)).rows] == ["SHEL.L"]
    assert [r.symbol for r in store.query(ScreenFilter(change_min=0)).rows] == ["AAPL"]
    assert [r.symbol for r in store.query(ScreenFilter(text="shell")).rows] == ["SHEL.L"]
    ascending = store.query(ScreenFilter(sort="price", ascending=True))
    assert [r.symbol for r in ascending.rows] == ["AAPL", "SHEL.L"]
    second = store.query(ScreenFilter(sort="symbol", ascending=True, size=1, offset=1))
    assert (second.total, [r.symbol for r in second.rows]) == (2, ["SHEL.L"])
    assert [r.symbol for r in store.query(ScreenFilter(instrument_type="INDEX")).rows] == ["^GSPC"]


@pytest.mark.parametrize(
    "criteria",
    [
        ScreenFilter(instrument_type="BOND"),
        ScreenFilter(sort="colour"),
        ScreenFilter(size=0),
        ScreenFilter(size=1000),
        ScreenFilter(offset=-1),
        ScreenFilter(price_min=5, price_max=1),
    ],
)
def test_an_invalid_screen_is_refused(store: ScreenerStore, criteria: ScreenFilter) -> None:
    with pytest.raises(ScreenerError):
        store.query(criteria)


def test_search_finds_a_symbol_or_part_of_a_name_best_match_first(store: ScreenerStore) -> None:
    _sync(store, Fake()).run()

    assert next(r.symbol for r in store.search("vwrl.l", 5)) == "VWRL.L"
    assert [r.symbol for r in store.search("all-world", 5)] == ["VWRL.L"]
    assert store.search("nothing like this", 5) == []
    assert store.search("%", 5) == []


def test_exchanges_are_listed_by_size_and_can_be_filtered_on(store: ScreenerStore) -> None:
    _sync(store, Fake()).run()

    assert store.exchanges("EQUITY") == [("LSE", 1), ("NMS", 1)]
    assert store.exchanges("EQUITY", "gb") == [("LSE", 1)]
    assert store.exchanges("INDEX") == []  # an index has no exchange
    assert [r.symbol for r in store.query(ScreenFilter(exchange="LSE")).rows] == ["SHEL.L"]
    assert store.query(ScreenFilter(exchange="XXX")).total == 0


def test_kuwaiti_fils_convert_like_pence(store: ScreenerStore) -> None:
    from equicast.screener._currencies import _rate_symbol

    assert _rate_symbol("KWF") == "KWDUSD=X"


def test_a_funds_size_is_its_net_assets() -> None:
    from equicast.market.providers.yfinance.snapshots import snapshot_from_quote

    fund = snapshot_from_quote({"symbol": "VOO", "netAssets": 1.7e12, "regularMarketPrice": 500})
    stock = snapshot_from_quote({"symbol": "AAPL", "marketCap": 3e12, "netAssets": 1.0})

    assert fund.market_cap == 1.7e12
    assert stock.market_cap == 3e12


def test_a_market_cap_too_large_to_be_real_is_ignored(store: ScreenerStore) -> None:
    bogus = Snapshot("AAPL", currency="USD", price=1.0, market_cap=5e15)
    store._sync_listings([APPLE])

    store._apply(["AAPL"], [bogus], {"USD": 1.0}, NOON)

    row = store.query(ScreenFilter()).rows[0]
    assert (row.price, row.market_cap_usd) == (1.0, None)
