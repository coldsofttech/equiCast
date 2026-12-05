"""End-to-end runs of the Screener through its public API, with a stand-in for the vendor."""

import threading
import time
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from equicast_market import MarketDataError, PriceBar, RateLimitError, Snapshot

from equicast_screener import Listing, ScreenerStore, ScreenerSync, ScreenFilter
from equicast_screener.sync import settings
from equicast_screener.sync.helpers import max_threads

NOON = datetime(2026, 11, 29, 12).timestamp()
LISTINGS = [
    Listing("AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD"),
    Listing("MSFT", "Microsoft", "EQUITY", "NMS", "us", "USD"),
    Listing("SAP.DE", "SAP SE", "EQUITY", "GER", "de", "EUR"),
    Listing("SPY", "SPDR S&P 500 ETF", "ETF", "PCX", "us", "USD"),
]
QUOTES = {
    "AAPL": Snapshot(
        "AAPL",
        "Apple Inc.",
        "NMS",
        "USD",
        200.0,
        1.0,
        3e12,
        30.0,
        0.5,
        5e7,
        sector="Technology",
        industry="Consumer Electronics",
    ),
    "MSFT": Snapshot(
        "MSFT",
        "Microsoft",
        "NMS",
        "USD",
        400.0,
        -2.0,
        3.1e12,
        35.0,
        0.8,
        2e7,
        sector="Technology",
        industry="Software",
    ),
    "SAP.DE": Snapshot(
        "SAP.DE",
        "SAP SE",
        "GER",
        "EUR",
        150.0,
        0.5,
        2e11,
        25.0,
        1.5,
        1e6,
        sector="Technology",
        industry="Software",
    ),
    "SPY": Snapshot("SPY", "SPDR S&P 500 ETF", "PCX", "USD", 500.0, 0.2, 5e11, None, 1.2, 8e7),
    "EURUSD=X": Snapshot("EURUSD=X", price=1.1),
}


class Vendor:
    """Answers every symbol it knows and records each batch asked for."""

    def __init__(self) -> None:
        self.batches: list[list[str]] = []
        self._lock = threading.Lock()

    def __call__(self, symbols: list[str]) -> list[Snapshot]:
        with self._lock:
            self.batches.append(list(symbols))
        return [QUOTES[s] for s in symbols if s in QUOTES]

    @property
    def symbols(self) -> set[str]:
        return {s for batch in self.batches for s in batch}


def _bars() -> list[PriceBar]:
    latest = date(2026, 11, 27)
    days = [latest - timedelta(days=n) for n in range(800, -1, -1)]
    return [PriceBar(day, c, c, c, c, 1.0) for c, day in enumerate(days, start=100)]


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "cache" / "screener" / "cache.db"


@pytest.fixture
def store(path: Path) -> ScreenerStore:
    return ScreenerStore(path)


def _sync(
    store: ScreenerStore,
    vendor: Callable[[list[str]], list[Snapshot]] | None = None,
    **kwargs: object,
) -> ScreenerSync:
    options: dict[str, object] = {"listings": lambda: LISTINGS, "clock": lambda: NOON, **kwargs}
    return ScreenerSync(store, vendor or Vendor(), **options)  # type: ignore[arg-type]


def _wait(condition: Callable[[], bool], timeout: float = 10.0) -> None:
    deadline = time.monotonic() + timeout
    while not condition() and time.monotonic() < deadline:
        time.sleep(0.005)
    assert condition(), "timed out waiting"


def test_a_first_refresh_builds_the_whole_screener(store: ScreenerStore) -> None:
    sync = _sync(store)

    assert sync.run() is True

    page = store.query(ScreenFilter())
    assert [row.symbol for row in page.rows] == ["MSFT", "AAPL", "SAP.DE"]
    assert page.total == 3
    assert store.query(ScreenFilter(instrument_type="ETF")).rows[0].symbol == "SPY"
    sap = next(row for row in page.rows if row.symbol == "SAP.DE")
    assert sap.market_cap_usd == pytest.approx(2e11 * 1.1)


def test_the_data_and_settings_survive_a_restart(path: Path) -> None:
    first = ScreenerStore(path)
    sync = _sync(first)
    sync.set_refresh_mode("weekly")
    sync.set_threads(min(1, max_threads()))
    sync.run()

    reopened = ScreenerStore(path)
    again = _sync(reopened)

    assert again.refresh_mode == "weekly"
    assert again.threads == min(1, max_threads())
    assert again.last_completed() == NOON
    assert again.is_due() is False
    assert reopened.counts() == (4, 4)


def test_clearing_forgets_the_data_but_keeps_the_settings_and_a_refresh_rebuilds_it(
    store: ScreenerStore,
) -> None:
    sync = _sync(store)
    sync.set_refresh_mode("manual")
    sync.run()

    store.clear()

    assert store.counts() == (0, 0)
    assert sync.last_completed() is None
    assert sync.refresh_mode == "manual"
    assert sync.run() is True
    assert store.counts() == (4, 4)


@pytest.mark.parametrize("threads", [0, 2])
def test_a_refresh_gives_the_same_result_on_one_thread_or_several(
    tmp_path: Path, threads: int
) -> None:
    sequential = ScreenerStore(tmp_path / "a.db")
    _sync(sequential).run()
    other = ScreenerStore(tmp_path / "b.db")
    sync = _sync(other)
    sync.set_threads(min(threads, max_threads()))
    sync.run()

    assert other.query(ScreenFilter(size=100)) == sequential.query(ScreenFilter(size=100))


def test_websites_growth_and_trends_are_looked_up_after_the_prices(store: ScreenerStore) -> None:
    phases: list[str] = []
    holder: dict[str, ScreenerSync] = {}

    def website(symbol: str) -> str:
        phases.append(holder["sync"].status().phase)
        return f"https://{symbol.lower()}.example"

    sync = holder["sync"] = _sync(store, website=website, history=lambda symbol, years: _bars())

    assert sync.run() is True

    assert set(phases) == {"profiles"}
    rows = {row.symbol: row for row in store.query(ScreenFilter(size=100)).rows}
    assert rows["AAPL"].website == "https://aapl.example"
    assert rows["AAPL"].cagr is not None
    assert rows["AAPL"].cagr > 0
    assert len(rows["AAPL"].trend) > 10
    status = sync.status()
    assert (status.state, status.phase) == ("idle", "profiles")
    assert status.done == status.total == 4


def test_a_screen_can_narrow_by_exchange_sector_and_industry(store: ScreenerStore) -> None:
    _sync(store).run()

    assert store.exchanges("EQUITY") == [("NMS", 2), ("GER", 1)]
    assert store.sectors("EQUITY") == [("Technology", 3)]
    assert store.industries("EQUITY", "Technology") == [
        ("Consumer Electronics", 1),
        ("Software", 2),
    ]
    software = store.query(ScreenFilter(industry="Software", exchange="NMS"))
    assert [row.symbol for row in software.rows] == ["MSFT"]


def test_a_rate_limit_is_waited_out_and_the_refresh_carries_on(
    store: ScreenerStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "RATE_LIMIT_WAITS", (0.05,))
    limited = {"left": 1}
    vendor = Vendor()

    def flaky(symbols: list[str]) -> list[Snapshot]:
        if limited["left"]:
            limited["left"] -= 1
            raise RateLimitError("slow down")
        return vendor(symbols)

    sync = _sync(store, flaky, clock=time.time)  # the pause is measured on the sync's clock

    assert sync.run() is True
    assert store.counts() == (4, 4)
    assert sync.status().resume_in == 0


def test_a_rate_limit_that_does_not_lift_fails_the_refresh_and_the_next_one_finishes_it(
    store: ScreenerStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "RATE_LIMIT_WAITS", ())
    vendor = Vendor()
    state = {"limited": True}

    def vendor_limited(symbols: list[str]) -> list[Snapshot]:
        if state["limited"]:
            raise RateLimitError("slow down")
        return vendor(symbols)

    sync = _sync(store, vendor_limited)

    assert sync.run() is False
    failed = sync.status()
    assert (failed.state, failed.rate_limited) == ("failed", True)
    assert store.counts() == (4, 0)

    state["limited"] = False
    assert sync.run() is True
    assert sync.status().state == "idle"
    assert store.counts() == (4, 4)


def test_a_vendor_that_goes_offline_keeps_what_was_already_stored(store: ScreenerStore) -> None:
    _sync(store).run()
    before = store.query(ScreenFilter(size=100))

    def offline(symbols: list[str]) -> list[Snapshot]:
        raise MarketDataError("offline")

    failing = _sync(store, offline)
    assert failing.run(force=True) is False

    status = failing.status()
    assert (status.state, status.error) == ("failed", "offline")
    assert store.query(ScreenFilter(size=100)) == before


def test_a_stopped_refresh_carries_on_at_the_next_one(
    store: ScreenerStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "BATCH_SIZE", 1)
    started, release = threading.Event(), threading.Event()
    vendor = Vendor()

    def slow(symbols: list[str]) -> list[Snapshot]:
        started.set()
        release.wait(10)
        return vendor(symbols)

    sync = _sync(store, slow)
    assert sync.start() is True
    assert started.wait(10)

    sync.stop()
    release.set()
    _wait(lambda: sync.status().state != "running")

    assert sync.status().state == "idle"
    assert store.counts()[1] < 4

    assert sync.run() is True
    assert store.counts() == (4, 4)


def test_the_screener_can_be_read_while_a_refresh_is_running(
    store: ScreenerStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "BATCH_SIZE", 1)
    vendor = Vendor()
    reached, release = threading.Event(), threading.Event()

    def gated(symbols: list[str]) -> list[Snapshot]:
        if len(vendor.batches) >= 2:
            reached.set()
            release.wait(10)
        return vendor(symbols)

    sync = _sync(store, gated)
    sync.start()
    assert reached.wait(10)

    status = sync.status()
    page = store.query(ScreenFilter(size=100))
    release.set()
    _wait(lambda: sync.status().state != "running")

    assert status.state == "running"
    assert 0 < status.done < status.total
    assert len(page.rows) == status.ready >= 1
    assert sync.status().ready == 4


def test_only_one_refresh_runs_at_a_time(store: ScreenerStore) -> None:
    started, release = threading.Event(), threading.Event()
    vendor = Vendor()

    def slow(symbols: list[str]) -> list[Snapshot]:
        started.set()
        release.wait(10)
        return vendor(symbols)

    sync = _sync(store, slow)
    assert sync.start() is True
    assert started.wait(10)

    assert sync.start() is False
    assert sync.run() is False

    release.set()
    _wait(lambda: sync.status().state != "running")
    assert store.counts() == (4, 4)


def test_search_and_filters_work_on_a_refreshed_store(store: ScreenerStore) -> None:
    _sync(store).run()

    assert [row.symbol for row in store.search("micro", 5)] == ["MSFT"]
    assert [row.symbol for row in store.search("aapl", 5)] == ["AAPL"]
    cheap = store.query(ScreenFilter(price_max=250.0, sort="price", ascending=True))
    assert [row.symbol for row in cheap.rows] == ["SAP.DE", "AAPL"]
