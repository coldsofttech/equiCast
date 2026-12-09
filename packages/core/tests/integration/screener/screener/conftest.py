from datetime import datetime
from pathlib import Path

import pytest

from equicast.errors import MarketDataError
from equicast.market import Snapshot
from equicast.screener import Listing, ScreenerStore, ScreenerSync

DAY = 24 * 3600


NOON = datetime(2026, 11, 29, 12).timestamp()


APPLE = Listing("AAPL", "Apple Inc.", "EQUITY", "NMS", "us", "USD")


SHELL = Listing("SHEL.L", "Shell plc", "EQUITY", "LSE", "gb", "GBp")


VWRL = Listing("VWRL.L", "Vanguard FTSE All-World UCITS ETF", "ETF", "LSE", "gb", "GBP")


SPX = Listing("^GSPC", "S&P 500", "INDEX", "", "global", "USD")


GHOST = Listing("GHOST", "Not a real company", "EQUITY", "NMS", "us", "USD")


LISTINGS = [APPLE, SHELL, VWRL, SPX, GHOST]


QUOTES = {
    "AAPL": Snapshot(
        "AAPL",
        currency="USD",
        price=200.0,
        change_percent=1.5,
        market_cap=3e12,
        pe_ratio=30.0,
        dividend_yield=0.5,
    ),
    "SHEL.L": Snapshot(
        "SHEL.L",
        currency="GBp",
        price=2700.0,
        change_percent=-0.4,
        market_cap=1.6e11,
        pe_ratio=9.0,
        dividend_yield=4.0,
    ),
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
