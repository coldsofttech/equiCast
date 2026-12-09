import time
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import pytest

from equicast.market import Snapshot
from equicast.screener import Listing, ScreenerStore, ScreenerSync


class Vendor:
    """Answers with the quote given for a symbol, and says nothing about the others."""

    def __init__(self, quotes: Iterable[Snapshot]) -> None:
        self.quotes = {quote.symbol: quote for quote in quotes}

    def __call__(self, symbols: list[str]) -> list[Snapshot]:
        return [self.quotes[s] for s in symbols if s in self.quotes]


def make_sync(
    store: ScreenerStore,
    listings: list[Listing],
    quotes: Iterable[Snapshot],
    **kwargs: Any,
) -> ScreenerSync:
    return ScreenerSync(store, Vendor(quotes), listings=lambda: listings, **kwargs)


def wait_until(condition: Callable[[], bool]) -> None:
    deadline = time.monotonic() + 10
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.01)


def stock_listing(symbol: str) -> Listing:
    return Listing(symbol, symbol, "EQUITY", "NMS", "us", "USD")


def stock_quote(symbol: str, market_cap: float, sector: str) -> Snapshot:
    return Snapshot(symbol, price=10.0, market_cap=market_cap, currency="USD", sector=sector)


STOCKS = [stock_listing(s) for s in ("BIG", "MID", "OIL")]
STOCK_QUOTES = [
    stock_quote("BIG", 3e12, "Technology"),
    stock_quote("MID", 1e11, "Technology"),
    stock_quote("OIL", 2e11, "Energy"),
]


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "screener.db"


@pytest.fixture
def store(path: Path) -> ScreenerStore:
    return ScreenerStore(path)
