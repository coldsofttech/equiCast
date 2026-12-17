"""A stand-in vendor and the sample answers the cache tests share."""

import time
from datetime import date, datetime
from typing import Any

import pytest

from equicast.market._models import (
    CompanyProfile,
    Dividend,
    EarningsEvent,
    Fundamentals,
    FundFacts,
    Instrument,
    InstrumentDetails,
    IntradaySeries,
    NewsArticle,
    PriceBar,
    Quote,
    Snapshot,
)


class FakeProvider:
    """A stand-in vendor that counts calls and returns whatever was set in ``results``."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self.results: dict[str, Any] = {}
        self.error: Exception | None = None

    def _call(self, name: str, *args: Any) -> Any:
        self.calls.append((name, args))
        if self.error is not None:
            raise self.error
        return self.results.get(name)

    def count(self, name: str) -> int:
        return sum(1 for called, _ in self.calls if called == name)

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        return self._call("search", query, limit) or []

    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        return self._call("snapshots", symbols) or []

    def website(self, symbol: str) -> str:
        return self._call("website", symbol) or ""

    def recent_history(self, symbol: str, years: int = 1) -> list[PriceBar]:
        return self._call("recent_history", symbol, years) or []

    def fund_facts(self, symbol: str) -> FundFacts:
        return self._call("fund_facts", symbol) or FundFacts()

    def details(self, symbol: str) -> InstrumentDetails | None:
        return self._call("details", symbol)  # type: ignore[no-any-return]

    def profile(self, symbol: str) -> CompanyProfile | None:
        return self._call("profile", symbol)  # type: ignore[no-any-return]

    def fundamentals(self, symbol: str) -> Fundamentals | None:
        return self._call("fundamentals", symbol)  # type: ignore[no-any-return]

    def history(self, symbol: str) -> list[PriceBar]:
        return self._call("history", symbol) or []

    def news(self, symbol: str) -> list[NewsArticle]:
        return self._call("news", symbol) or []

    def events(self, symbol: str) -> list[Any]:
        return self._call("events", symbol) or []

    def dividends(self, symbol: str) -> list[Dividend]:
        return self._call("dividends", symbol) or []

    def fund_holdings(self, symbol: str) -> Any:
        return self._call("fund_holdings", symbol)

    def ex_dividend(self, symbol: str) -> str:
        return self._call("ex_dividend", symbol) or ""

    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries:
        return self._call("intraday", symbol, interval) or IntradaySeries()

    def quote(self, symbol: str) -> Quote | None:
        return self._call("quote", symbol)  # type: ignore[no-any-return]

    def market_open(self, symbol: str) -> bool | None:
        return self._call("market_open", symbol)  # type: ignore[no-any-return]

    def icon(self, website: str) -> bytes | None:
        return self._call("icon", website)  # type: ignore[no-any-return]


TODAY = date.today()
BAR = PriceBar(TODAY, 1.0, 2.0, 0.5, 1.5, 100.0)
ARTICLE = NewsArticle("T", "P", "https://x.example", datetime(2026, 3, 1, 12))
DIVIDEND = Dividend(TODAY, 0.5)
EVENT = EarningsEvent(TODAY, 1.0)
INSTRUMENT = Instrument("AAPL", "Apple Inc.")


# (method, shipped value, whether the vendor answer is a list, whether an empty answer is kept)
CACHED_OBJECTS: list[tuple[str, Any]] = [
    ("details", InstrumentDetails("AAPL", "Apple Inc.")),
    ("profile", CompanyProfile(sector="Tech")),
    ("fundamentals", Fundamentals(price=1.0)),
    ("market_open", True),
]


CACHED_LISTS: list[tuple[str, Any]] = [
    ("history", BAR),
    ("news", ARTICLE),
    ("events", EVENT),
    ("dividends", DIVIDEND),
]


UNCACHED: list[tuple[str, tuple[Any, ...], Any]] = [
    ("snapshots", (["AAPL"],), [Snapshot("AAPL")]),
    ("website", ("AAPL",), "https://apple.com"),
    ("recent_history", ("AAPL", 1), [BAR]),
    ("intraday", ("AAPL", "1h"), IntradaySeries()),
    ("quote", ("AAPL",), Quote(1.0)),
]


DAY = 24 * 60 * 60
_REAL_CLOCK = time.time


def later(monkeypatch: pytest.MonkeyPatch, seconds: float) -> None:
    """Make the clock ``seconds`` later than the real time, however often this is called."""
    now = _REAL_CLOCK()
    monkeypatch.setattr(time, "time", lambda: now + seconds)
