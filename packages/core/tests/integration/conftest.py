"""Shared set-up: one database file, cheap password hashing and a fake network.

Everything the library does with SQLite, the disk cache, the logging files and the community lists
is real. Only the outside world is replaced: Yahoo Finance by ``FakeVendor`` and the GitHub Pages
lists by ``Server``.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from email.message import Message
from pathlib import Path
from typing import Any
from urllib.request import Request

import pytest

from equicast._security import _passwords as passwords
from equicast.errors import MarketDataError
from equicast.market import (
    CompanyProfile,
    Dividend,
    Fundamentals,
    Instrument,
    InstrumentDetails,
    IntradaySeries,
    NewsArticle,
    PriceBar,
    Quote,
    Snapshot,
    SplitEvent,
)


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    """scrypt at a low cost, so the tests that sign people in many times stay quick."""
    monkeypatch.setitem(passwords._SCRYPT, "n", 2**4)


@pytest.fixture(autouse=True)
def app_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Send every default location (database, logs, community lists) to a temporary folder."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "appdata"))
    return tmp_path / "appdata"


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "equicast._db"


# --- a vendor that answers from memory ------------------------------------------------------------


def growing_history(years: int = 6, rate: float = 0.10, start: float = 100.0) -> list[PriceBar]:
    """Daily bars whose close grows by ``rate`` a year, ending today."""
    end = date.today()
    first = end - timedelta(days=round(365.25 * years))
    bars: list[PriceBar] = []
    day = first
    while day <= end:
        elapsed = (day - first).days / 365.25
        close = start * (1 + rate) ** elapsed
        # Every third day closes near its high (buying), the rest near their low (selling).
        high, low = (
            (close * 1.005, close * 0.97)
            if day.toordinal() % 3 == 0
            else (close * 1.03, close * 0.995)
        )
        bars.append(PriceBar(day, close, high, low, close, 1_000.0))
        day += timedelta(days=1)
    return bars


class FakeVendor:
    """A ``MarketDataProvider`` over a few symbols, recording every call."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self.offline = False
        self.instruments = [
            Instrument("AAPL", "Apple Inc.", "NMS", "Equity", "https://www.apple.com"),
            Instrument("VWRL.L", "Vanguard FTSE All-World", "LSE", "ETF", "https://vanguard.com"),
        ]
        self.history_by_symbol: dict[str, list[PriceBar]] = {"AAPL": growing_history()}
        self.fundamentals_by_symbol: dict[str, Fundamentals] = {
            "AAPL": Fundamentals(
                currency="USD",
                price=200.0,
                market_cap=3e12,
                trailing_eps=8.0,
                trailing_pe=99.0,
                dividend_rate=1.0,
                dividends_last_year=4,
                beta=1.2,
                day_low=198.0,
                day_high=202.0,
            ),
            "VOD.L": Fundamentals(currency="GBp", price=70.0),
        }
        self.dividends_by_symbol: dict[str, list[Dividend]] = {
            "AAPL": [Dividend(date(2026, 1, 15), 0.25), Dividend(date(2026, 4, 15), 0.26)],
            "VOD.L": [Dividend(date(2026, 2, 1), 2.0)],
        }
        self.news_items: list[NewsArticle] = []

    def _call(self, name: str, *args: Any) -> None:
        self.calls.append((name, args))
        if self.offline:
            raise MarketDataError("the vendor is unreachable")

    def count(self, name: str) -> int:
        return sum(1 for called, _ in self.calls if called == name)

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        self._call("search", query, limit)
        needle = query.lower()
        return [
            i for i in self.instruments if needle in i.symbol.lower() or needle in i.name.lower()
        ][:limit]

    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        self._call("snapshots", symbols)
        return [Snapshot(s, price=1.0) for s in symbols if s in self.history_by_symbol]

    def website(self, symbol: str) -> str:
        self._call("website", symbol)
        return next((i.website for i in self.instruments if i.symbol == symbol), "")

    def recent_history(self, symbol: str, years: int = 1) -> list[PriceBar]:
        self._call("recent_history", symbol)
        return self.history_by_symbol.get(symbol, [])[-400:]

    def details(self, symbol: str) -> InstrumentDetails | None:
        self._call("details", symbol)
        found = next((i for i in self.instruments if i.symbol == symbol), None)
        return InstrumentDetails(symbol, found.name) if found else None

    def profile(self, symbol: str) -> CompanyProfile | None:
        self._call("profile", symbol)
        return CompanyProfile(sector="Technology") if symbol == "AAPL" else None

    def fundamentals(self, symbol: str) -> Fundamentals | None:
        self._call("fundamentals", symbol)
        return self.fundamentals_by_symbol.get(symbol)

    def history(self, symbol: str) -> list[PriceBar]:
        self._call("history", symbol)
        return list(self.history_by_symbol.get(symbol, []))

    def dividends(self, symbol: str) -> list[Dividend]:
        self._call("dividends", symbol)
        return list(self.dividends_by_symbol.get(symbol, []))

    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries:
        self._call("intraday", symbol, interval)
        return IntradaySeries()

    def news(self, symbol: str) -> list[NewsArticle]:
        self._call("news", symbol)
        return list(self.news_items)

    def events(self, symbol: str) -> list[SplitEvent]:
        self._call("events", symbol)
        return [SplitEvent(date(2020, 8, 31), 4.0)] if symbol == "AAPL" else []

    def quote(self, symbol: str) -> Quote | None:
        self._call("quote", symbol)
        return Quote(200.0, 199.0, "USD") if symbol == "AAPL" else None

    def market_open(self, symbol: str) -> bool | None:
        self._call("market_open", symbol)
        return True

    def icon(self, website: str) -> bytes | None:
        self._call("icon", website)
        return b"icon"


@pytest.fixture
def vendor() -> FakeVendor:
    return FakeVendor()


def recent(days: int, title: str = "Headline") -> NewsArticle:
    return NewsArticle(
        title,
        "Publisher",
        f"https://news.example/{title}",
        datetime.now().astimezone() - timedelta(days=days),
    )


# --- GitHub Pages --------------------------------------------------------------------------------


class Reply:
    def __init__(self, body: bytes, etag: str | None = None) -> None:
        self.body = body
        self.headers = Message()
        if etag:
            self.headers["ETag"] = etag

    def __enter__(self) -> Reply:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def read(self, size: int = -1) -> bytes:
        return self.body if size < 0 else self.body[:size]


class Server:
    """Serves the community lists by address, and records who asked for what."""

    def __init__(self) -> None:
        self.pages: dict[str, tuple[Any, str | None]] = {}
        self.requests: list[Request] = []
        self.offline = False

    def publish(self, url: str, payload: Any, etag: str | None = None) -> None:
        self.pages[url] = (payload, etag)

    def __call__(self, request: Request, timeout: float | None = None) -> Reply:
        self.requests.append(request)
        if self.offline:
            raise OSError("offline")
        payload, etag = self.pages[request.full_url]
        return Reply(json.dumps(payload).encode(), etag)


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Server:
    fake = Server()
    monkeypatch.setattr("urllib.request.urlopen", fake)
    return fake
