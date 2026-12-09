import threading
import time
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from equicast.market import PriceBar, Snapshot
from equicast.screener import Listing, ScreenerStore, ScreenerSync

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
    options: dict[str, object] = {
        "listings": lambda: LISTINGS,
        "clock": lambda: NOON,
        "growth": lambda bars, years: (bars[-1].close / bars[0].close - 1, 0.2),
        **kwargs,
    }
    return ScreenerSync(store, vendor or Vendor(), **options)  # type: ignore[arg-type]


def _wait(condition: Callable[[], bool], timeout: float = 10.0) -> None:
    deadline = time.monotonic() + timeout
    while not condition() and time.monotonic() < deadline:
        time.sleep(0.005)
    assert condition(), "timed out waiting"
