from datetime import datetime
from pathlib import Path

import pytest
from equicast_market import Listing, MarketDataError, Snapshot

from equicast import ScreenerStore, ScreenerSync, ScreenFilter, ValidationError
from equicast.market import MarketSearch
from equicast.screener import sync as sync_module

DAY = 24 * 3600
NOON = datetime(2026, 11, 29, 12).timestamp()

APPLE = Listing("AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD")
SHELL = Listing("SHEL.L", "Shell plc", "EQUITY", "LSE", "gb", "GBp")
VWRL = Listing("VWRL.L", "Vanguard FTSE All-World UCITS ETF", "ETF", "LSE", "gb", "GBP")
SPX = Listing("^GSPC", "S&P 500", "INDEX", "", "global", "USD")
GHOST = Listing("GHOST", "Not a real company", "EQUITY", "NMS", "us", "USD")
LISTINGS = [APPLE, SHELL, VWRL, SPX, GHOST]

QUOTES = {
    "AAPL": Snapshot("AAPL", currency="USD", price=200.0, change_percent=1.5,
                     market_cap=3e12, pe_ratio=30.0, dividend_yield=0.5),
    "SHEL.L": Snapshot("SHEL.L", currency="GBp", price=2700.0, change_percent=-0.4,
                       market_cap=1.6e11, pe_ratio=9.0, dividend_yield=4.0),
    "VWRL.L": Snapshot("VWRL.L", currency="GBP", price=130.0, change_percent=0.2),
    "^GSPC": Snapshot("^GSPC", currency="USD", price=5000.0, change_percent=0.1),
    "GBPUSD=X": Snapshot("GBPUSD=X", currency="USD", price=1.25),
}


class Fake:
    """A stand-in for the market data vendor that records the batches it was asked for."""

    def __init__(self, *, fail: bool = False) -> None:
        self.batches: list[list[str]] = []
        self.fail = fail

    def __call__(self, symbols: list[str]) -> list[Snapshot]:
        if self.fail:
            raise MarketDataError("offline")
        self.batches.append(symbols)
        return [QUOTES[symbol] for symbol in symbols if symbol in QUOTES]


class Clock:
    def __init__(self, now: float = NOON) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def store(tmp_path: Path) -> ScreenerStore:
    return ScreenerStore(tmp_path / "screener.db")


def _sync(
    store: ScreenerStore,
    fake: Fake,
    clock: Clock | None = None,
    listings: list[Listing] | None = None,
) -> ScreenerSync:
    return ScreenerSync(store, fake, lambda: listings or LISTINGS, clock or Clock())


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
    monkeypatch.setattr(sync_module, "BATCH_SIZE", 2)
    fake = Fake()

    _sync(store, fake).run()

    sizes = [len(batch) for batch in fake.batches if "GBPUSD=X" not in batch]
    assert sizes == [2, 2, 1]


def test_fresh_rows_are_not_fetched_again_unless_forced(store: ScreenerStore) -> None:
    fake = Fake()
    sync = _sync(store, fake)
    sync.run()
    fake.batches.clear()

    sync.run()
    assert [s for batch in fake.batches for s in batch if s != "GBPUSD=X"] == []

    sync.run(force=True)
    assert "AAPL" in [s for batch in fake.batches for s in batch]


def test_a_failed_refresh_reports_it_and_keeps_what_was_stored(store: ScreenerStore) -> None:
    good = _sync(store, Fake())
    good.run()
    broken = _sync(store, Fake(fail=True))

    assert broken.run(force=True) is False

    status = broken.status()
    assert (status.state, status.error) == ("failed", "offline")
    assert store.query(ScreenFilter()).total == 2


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
        store.set_meta("last_completed", str(last))

    assert sync.is_due() is due


def test_the_refresh_mode_defaults_to_daily_and_rejects_unknown_ones(store: ScreenerStore) -> None:
    sync = _sync(store, Fake())
    assert sync.refresh_mode == "daily"

    with pytest.raises(ValidationError):
        sync.set_refresh_mode("hourly")


def test_listings_no_longer_shipped_are_removed_and_new_ones_added(store: ScreenerStore) -> None:
    store.sync_listings(LISTINGS)
    assert store.sync_listings([APPLE, Listing("NEW", "New Co", "EQUITY", "NMS", "us", "USD")]) == 2
    assert {row.symbol for row in store.search("", 5)} == set()
    assert [row.symbol for row in store.search("new", 5)] == ["NEW"]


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
    with pytest.raises(ValidationError):
        store.query(criteria)


def test_search_finds_a_symbol_or_part_of_a_name_best_match_first(store: ScreenerStore) -> None:
    _sync(store, Fake()).run()

    assert next(r.symbol for r in store.search("vwrl.l", 5)) == "VWRL.L"
    assert [r.symbol for r in store.search("all-world", 5)] == ["VWRL.L"]
    assert store.search("nothing like this", 5) == []
    assert store.search("%", 5) == []


class _Silent:
    def search(self, query: str, limit: int) -> list[object]:
        return []


class _Broken:
    def search(self, query: str, limit: int) -> list[object]:
        raise MarketDataError("offline")


def test_a_search_the_vendor_cannot_answer_falls_back_to_the_local_data(
    store: ScreenerStore,
) -> None:
    _sync(store, Fake()).run()

    for vendor in (_Silent(), _Broken()):
        found = MarketSearch(vendor, store).search("vanguard")  # type: ignore[arg-type]
        assert [(i.symbol, i.instrument_type) for i in found] == [("VWRL.L", "ETF")]


def test_a_vendor_failure_with_nothing_local_is_still_raised(store: ScreenerStore) -> None:
    with pytest.raises(MarketDataError):
        MarketSearch(_Broken(), store).search("vanguard")  # type: ignore[arg-type]


def test_a_market_cap_too_large_to_be_real_is_ignored(store: ScreenerStore) -> None:
    bogus = Snapshot("AAPL", currency="USD", price=1.0, market_cap=5e15)
    store.sync_listings([APPLE])

    store.apply(["AAPL"], [bogus], {"USD": 1.0}, NOON)

    row = store.query(ScreenFilter()).rows[0]
    assert (row.price, row.market_cap_usd) == (1.0, None)


def test_a_funds_size_is_its_net_assets() -> None:
    from equicast_market.providers.yfinance.snapshots import snapshot_from_quote

    fund = snapshot_from_quote({"symbol": "VOO", "netAssets": 1.7e12, "regularMarketPrice": 500})
    stock = snapshot_from_quote({"symbol": "AAPL", "marketCap": 3e12, "netAssets": 1.0})

    assert fund.market_cap == 1.7e12
    assert stock.market_cap == 3e12


def test_kuwaiti_fils_convert_like_pence(store: ScreenerStore) -> None:
    from equicast.screener.currencies import rate_symbol

    assert rate_symbol("KWF") == "KWDUSD=X"


def test_exchanges_are_listed_by_size_and_can_be_filtered_on(store: ScreenerStore) -> None:
    _sync(store, Fake()).run()

    assert store.exchanges("EQUITY") == [("LSE", 1), ("NMS", 1)]
    assert store.exchanges("EQUITY", "gb") == [("LSE", 1)]
    assert store.exchanges("INDEX") == []  # an index has no exchange
    assert [r.symbol for r in store.query(ScreenFilter(exchange="LSE")).rows] == ["SHEL.L"]
    assert store.query(ScreenFilter(exchange="XXX")).total == 0
