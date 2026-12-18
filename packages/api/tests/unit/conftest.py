"""Fixtures for the router tests: a real database, a signed-in user and a fake market."""

from typing import TYPE_CHECKING, Any

import pytest
from equicast import EquiCast, UserExistsError
from equicast.market import IntradaySeries
from fastapi.testclient import TestClient

from equicast_api._config import get_settings
from equicast_api._main import create_app
from equicast_api._prefetch import get_history_prefetch
from equicast_api._routers._v1._market._common import (
    _get_market_search,
    _get_shared_market,
    get_live_quotes,
)
from equicast_api._sessions import get_equicast

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from equicast import User


@pytest.fixture(autouse=True)
def _cheap_hashing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Cheap scrypt, so tests that sign people in stay quick."""
    from equicast._security import _passwords as passwords

    monkeypatch.setitem(passwords._SCRYPT, "n", 2**4)


class FakeMarket:
    """Stands in for ``MarketSearch``: answers from ``results`` and records every call.

    A result that is an exception is raised instead of returned.
    """

    def __init__(self) -> None:
        self.results: dict[str, Any] = {}
        self.calls: list[tuple[str, tuple[Any, ...]]] = []

    def _call(self, name: str, *args: Any) -> Any:
        self.calls.append((name, args))
        value = self.results.get(name)
        if isinstance(value, Exception):
            raise value
        return value

    def called(self, name: str) -> list[tuple[Any, ...]]:
        return [args for called, args in self.calls if called == name]

    def search(self, q: str, limit: int = 10) -> Any:
        return self._call("search", q, limit) or []

    def quick_search(self, q: str, limit: int = 5) -> Any:
        return self._call("quick_search", q, limit) or []

    def snapshots(self, symbols: list[str]) -> Any:
        found = self._call("snapshots", symbols)
        if found is None and self.results.get("quote") is not None:
            # With no snapshots set, price every symbol asked for at the one ``quote`` result.
            from equicast.market import Snapshot

            quote = self.results["quote"]
            return [Snapshot(s, price=quote.price, currency=quote.currency) for s in symbols]
        return found or []

    def remember_isins(self, found: Any) -> None:
        self._call("remember_isins", list(found))

    def lookup_fund_facts(self, symbol: str) -> Any:
        return self._call("lookup_fund_facts", symbol)

    def quote(self, symbol: str) -> Any:
        return self._call("quote", symbol)

    def ex_dividend(self, symbol: str) -> str:
        return self._call("ex_dividend", symbol) or ""

    def details(self, symbol: str) -> Any:
        return self._call("details", symbol)

    def market_open(self, symbol: str) -> Any:
        return self._call("market_open", symbol)

    def cagr(self, symbol: str) -> Any:
        return self._call("cagr", symbol) or {}

    def history(self, symbol: str) -> Any:
        return self._call("history", symbol) or []

    def intraday(self, symbol: str, interval: str = "1h") -> Any:
        return self._call("intraday", symbol, interval) or IntradaySeries()

    def stats(self, symbol: str) -> Any:
        return self._call("stats", symbol)

    def profile(self, symbol: str) -> Any:
        return self._call("profile", symbol)

    def pressure(self, symbol: str) -> Any:
        return self._call("pressure", symbol)

    def news(self, symbol: str, days: int = 30) -> Any:
        return self._call("news", symbol, days) or []

    def dividends(self, symbol: str, currency: str) -> Any:
        return self._call("dividends", symbol, currency) or []

    def fund_holdings(self, symbol: str) -> Any:
        return self._call("fund_holdings", symbol)

    def events(self, symbol: str) -> Any:
        return self._call("events", symbol) or []

    def icon(self, website: str) -> Any:
        return self._call("icon", website)

    def clear_cache(self) -> None:
        self._call("clear_cache")


class FakeLive:
    """Stands in for ``LiveQuotes``."""

    def __init__(self) -> None:
        self.answer: tuple[Any, Any] = (None, None)
        self.calls: list[tuple[str, str, int]] = []
        self.stored: list[tuple[str, str, Any]] = []
        self.missed: list[tuple[str, str]] = []

    def watch(self, provider: str, symbol: str, minutes: int) -> tuple[Any, Any]:
        self.calls.append((provider, symbol, minutes))
        return self.answer

    def store(self, provider: str, symbol: str, quote: Any) -> None:
        self.stored.append((provider, symbol, quote))

    def cooling(self, provider: str, symbol: str) -> bool:
        return False

    def miss(self, provider: str, symbol: str) -> None:
        self.missed.append((provider, symbol))


class FakePrefetch:
    """Stands in for ``HistoryPrefetch``: records what is queued and fetches nothing."""

    def __init__(self) -> None:
        self.requests: list[tuple[str, list[str]]] = []

    def request(self, scope: str, symbols: Any, fetch: Any) -> int:
        self.requests.append((scope, list(symbols)))
        return len(self.requests[-1][1])


@pytest.fixture
def prefetch() -> FakePrefetch:
    return FakePrefetch()


@pytest.fixture
def equicast(tmp_path: Path) -> EquiCast:
    """The equiCast database, on a temporary file."""
    return EquiCast(tmp_path / "api.db")


@pytest.fixture
def market() -> FakeMarket:
    return FakeMarket()


@pytest.fixture
def live() -> FakeLive:
    return FakeLive()


@pytest.fixture
def client(
    equicast: EquiCast,
    market: FakeMarket,
    live: FakeLive,
    prefetch: FakePrefetch,
    monkeypatch: pytest.MonkeyPatch,
) -> TestClient:
    """An app on the database above, with the fake market and live prices."""
    monkeypatch.setenv("EQUICAST_API_AUTH_MODE", "none")
    get_settings.cache_clear()
    app = create_app()
    app.dependency_overrides[get_equicast] = lambda: equicast
    app.dependency_overrides[_get_market_search] = lambda: market
    app.dependency_overrides[_get_shared_market] = lambda: market
    app.dependency_overrides[get_live_quotes] = lambda: live
    app.dependency_overrides[get_history_prefetch] = lambda: prefetch
    return TestClient(app)


@pytest.fixture(autouse=True)
def _no_market_warm_up(monkeypatch: pytest.MonkeyPatch) -> None:
    """Signing in must not reach the real market vendor from a test."""
    from equicast_api._routers._v1._market import _warm

    monkeypatch.setattr(_warm, "_warm_market", lambda: None)


@pytest.fixture(autouse=True)
def market_requests(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """Keep the market sync off the real vendor, and record the symbols asked to be synced."""
    from equicast_api import _market_sync

    requested: list[list[str]] = []
    monkeypatch.setattr(_market_sync, "request_market_sync", requested.append)
    monkeypatch.setattr(_market_sync, "start_market_sync", lambda: None)
    monkeypatch.setattr(_market_sync, "stored_quotes", lambda symbols: {})
    monkeypatch.setattr(_market_sync, "stored_closes", lambda symbols, interval=None: {})
    monkeypatch.setattr(_market_sync, "history_pending", lambda symbols: set())
    monkeypatch.setattr(_market_sync, "stored_intraday", lambda symbol, interval="1h": None)
    monkeypatch.setattr(_market_sync, "stored_news_image", lambda url: None)
    monkeypatch.setattr(_market_sync, "keep_news_image", lambda url, image, kind: None)
    monkeypatch.setattr(_market_sync, "refresh_minutes", lambda: None)
    monkeypatch.setattr(_market_sync, "stored_profiles", lambda symbols: {})
    monkeypatch.setattr(_market_sync, "stored_market_caps", lambda symbols: {})
    monkeypatch.setattr(_market_sync, "stored_fund_holdings", lambda symbols: {})
    return requested


@pytest.fixture
def make_user(equicast: EquiCast, client: TestClient) -> Callable[..., User]:
    """Register a user, sign them in and send their token with the client's requests."""

    def build(name: str = "alice", password: str = "correct horse", recovery: bool = True) -> User:  # noqa: S107
        answers = [(0, "Tom and Jerry"), (1, "Springfield"), (2, "Rex")] if recovery else None
        try:
            user = equicast.register(name, password, answers)
        except UserExistsError:
            user = equicast.login(name, password).user
        token = client.post("/api/v1/auth/login", json={"username": name, "password": password})
        client.headers["Authorization"] = f"Bearer {token.json()['token']}"
        return user

    return build
