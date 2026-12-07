"""A stand-in for Yahoo Finance, so the whole stack runs end to end without a network.

``world`` installs a fake ``yfinance`` package that serves a small in-memory market. Everything
above it is real: the factory, the disk cache, the throttled Yahoo provider, the loaders and the
models. ``clock`` replaces waiting, so the provider's one-second spacing and retries cost nothing.
"""

import sys
import types
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from equicast_market.config import CacheTtls
from equicast_market.providers import Provider, create_provider

pd = pytest.importorskip("pandas")
pytest.importorskip("diskcache")

QUERY1 = "https://query1.finance.yahoo.com"
ZONE = "America/New_York"


def _daily(days: int = 30, start_price: float = 100.0) -> Any:
    index = pd.date_range(end=pd.Timestamp.now(tz=ZONE).normalize(), periods=days, freq="B")
    close = [start_price + i for i in range(len(index))]
    return pd.DataFrame(
        {
            "Open": [c - 1 for c in close],
            "High": [c + 2 for c in close],
            "Low": [c - 2 for c in close],
            "Close": close,
            "Volume": [1000.0 + i for i in range(len(index))],
        },
        index=index,
    )


def _hourly() -> Any:
    day = pd.Timestamp.now(tz=ZONE).normalize() - pd.Timedelta(days=1)
    index = pd.DatetimeIndex([day + pd.Timedelta(hours=h) for h in range(9, 16)])
    close = [200.0 + i for i in range(len(index))]
    return pd.DataFrame(
        {
            "Open": close,
            "High": [c + 1 for c in close],
            "Low": [c - 1 for c in close],
            "Close": close,
            "Volume": [500.0] * len(index),
        },
        index=index,
    )


def _dividends() -> Any:
    now = pd.Timestamp.now(tz=ZONE)
    index = pd.DatetimeIndex([now - pd.Timedelta(days=d) for d in (20, 110, 200, 600)])
    return pd.Series([0.25, 0.25, 0.24, 0.22], index=index).sort_index()


class World:
    """The fake market and a log of every request made to it."""

    def __init__(self) -> None:
        self.requests: list[tuple[str, str]] = []
        self.failures: dict[str, int] = {}
        self.outage = False
        self.tickers: dict[str, dict[str, Any]] = {
            "AAPL": {
                "info": {
                    "quoteType": "EQUITY",
                    "longName": "Apple Inc.",
                    "shortName": "Apple",
                    "exchange": "NMS",
                    "currency": "USD",
                    "website": "https://www.apple.com",
                    "sector": "Technology",
                    "industry": "Consumer Electronics",
                    "longBusinessSummary": "Designs phones and computers.",
                    "address1": "One Apple Park Way",
                    "city": "Cupertino",
                    "state": "CA",
                    "zip": "95014",
                    "country": "United States",
                    "fullTimeEmployees": 164000,
                    "firstTradeDateMilliseconds": 345479400000,
                    "companyOfficers": [
                        {"name": "Tim Cook", "title": "CEO & Director"},
                        {"name": "Kevan Parekh", "title": "CFO"},
                    ],
                    "currentPrice": 200.5,
                    "regularMarketPreviousClose": 199.0,
                    "regularMarketDayLow": 198.0,
                    "regularMarketDayHigh": 202.0,
                    "marketCap": 3.0e12,
                    "trailingEps": 6.0,
                    "trailingPE": 33.4,
                    "debtToEquity": 150.0,
                    "freeCashflow": 100.0,
                    "sharesOutstanding": 4.0,
                    "marketState": "REGULAR",
                },
                "isin": "US0378331005",
                "dividends": _dividends(),
                "daily": _daily(),
                "hourly": _hourly(),
                "metadata": {},
                "splits": pd.Series([4.0], index=pd.DatetimeIndex(["2020-08-31"], tz=ZONE)),
                "upgrades": pd.DataFrame(
                    {"Firm": ["Acme"], "Action": ["up"], "FromGrade": ["Hold"], "ToGrade": ["Buy"]},
                    index=pd.DatetimeIndex(["2026-02-02"], tz=ZONE),
                ),
                "earnings": pd.DataFrame(
                    {"EPS Estimate": [1.5], "Reported EPS": [1.6], "Surprise(%)": [6.7]},
                    index=pd.DatetimeIndex(["2026-01-30"], tz=ZONE),
                ),
                "news": [
                    {
                        "content": {
                            "title": "Apple unveils new chip",
                            "pubDate": "2026-03-02T14:30:00Z",
                            "canonicalUrl": {"url": "https://news.example.com/apple-chip"},
                            "provider": {"displayName": "Example News"},
                            "summary": "A faster chip.",
                            "thumbnail": {"originalUrl": "https://img.newsfeed.example/chip.jpg"},
                        }
                    },
                    {"content": {"title": "", "pubDate": "2026-03-01T00:00:00Z"}},
                ],
            },
            "VTI": {
                "info": {
                    "quoteType": "ETF",
                    "longName": "Vanguard Total Stock Market ETF",
                    "exchange": "PCX",
                    "currency": "USD",
                    "fundFamily": "Vanguard",
                    "marketState": "CLOSED",
                    "currentPrice": 280.0,
                },
                "isin": "US9229087690",
                "dividends": _dividends(),
                "daily": _daily(start_price=250.0),
                "hourly": _hourly(),
                "metadata": {},
                "splits": None,
                "upgrades": None,
                "earnings": None,
                "news": [],
            },
            "^FTSE": {
                "info": {
                    "quoteType": "INDEX",
                    "longName": "FTSE 100",
                    "exchange": "FGI",
                    "currency": "GBP",
                    "marketState": "PRE",
                },
                "isin": "",
                "dividends": None,
                "daily": _daily(start_price=8000.0),
                "hourly": _hourly(),
                "metadata": {},
                "splits": None,
                "upgrades": None,
                "earnings": None,
                "news": [],
            },
            "SAP.DE": {
                "info": {
                    "quoteType": "EQUITY",
                    "longName": "SAP SE",
                    "exchange": "GER",
                    "currency": "EUR",
                    "website": "https://www.sap.com",
                },
                "isin": "DE0007164600",
                "dividends": None,
                "daily": _daily(start_price=150.0),
                "hourly": _hourly(),
                "metadata": {},
                "splits": None,
                "upgrades": None,
                "earnings": None,
                "news": [],
                "fast_info": types.SimpleNamespace(
                    last_price=151.5, previous_close=150.0, currency="EUR"
                ),
            },
        }

    # -- request log -----------------------------------------------------------------------

    def count(self, kind: str | None = None, symbol: str | None = None) -> int:
        return sum(
            1
            for k, s in self.requests
            if (kind is None or k == kind) and (symbol is None or s == symbol)
        )

    def _record(self, kind: str, symbol: str) -> None:
        self.requests.append((kind, symbol))
        if self.outage:
            raise OSError("Yahoo Finance is unreachable")
        if self.failures.get(kind, 0) > 0:
            self.failures[kind] -= 1
            raise OSError(f"temporary failure of {kind}")

    # -- the fake yfinance -----------------------------------------------------------------

    def module(self) -> types.ModuleType:
        world = self
        root = types.ModuleType("yfinance")

        class Ticker:
            def __init__(self, symbol: str) -> None:
                self.symbol = symbol

            def _data(self) -> dict[str, Any]:
                return world.tickers.get(self.symbol, {})

            @property
            def info(self) -> dict[str, Any]:
                world._record("info", self.symbol)
                return dict(self._data().get("info", {}))

            @property
            def isin(self) -> str:
                return str(self._data().get("isin", ""))

            @property
            def dividends(self) -> Any:
                series = self._data().get("dividends")
                return series if series is not None else pd.Series(dtype=float)

            @property
            def history_metadata(self) -> dict[str, Any]:
                return dict(self._data().get("metadata", {}))

            @property
            def fast_info(self) -> Any:
                return self._data()["fast_info"]

            def get_dividends(self) -> Any:
                world._record("dividends", self.symbol)
                return self._data().get("dividends")

            def get_splits(self) -> Any:
                world._record("splits", self.symbol)
                return self._data().get("splits")

            def get_upgrades_downgrades(self) -> Any:
                world._record("ratings", self.symbol)
                return self._data().get("upgrades")

            def get_earnings_dates(self, limit: int = 12) -> Any:
                world._record("earnings", self.symbol)
                return self._data().get("earnings")

            def get_news(self, count: int = 10) -> Any:
                world._record("news", self.symbol)
                return self._data().get("news", [])

            def history(self, **kwargs: Any) -> Any:
                if "interval" in kwargs:
                    world._record("intraday", self.symbol)
                    return self._data()["hourly"].copy()
                world._record("history", self.symbol)
                return self._data()["daily"].copy()

        class Search:
            def __init__(self, query: str, max_results: int = 8, news_count: int = 8) -> None:
                world._record("search", query)
                needle = query.lower()
                found = [
                    {
                        "symbol": symbol,
                        "quoteType": data["info"]["quoteType"],
                        "longname": data["info"].get("longName"),
                        "exchDisp": data["info"].get("exchange"),
                        "typeDisp": data["info"]["quoteType"].title(),
                    }
                    for symbol, data in world.tickers.items()
                    if needle in symbol.lower()
                    or needle in data["info"].get("longName", "").lower()
                ]
                found.append({"symbol": "AAPL240621C", "quoteType": "OPTION"})
                self.quotes = found[:max_results] if needle == "limit" else found

        root.Ticker = Ticker  # type: ignore[attr-defined]
        root.Search = Search  # type: ignore[attr-defined]
        return root

    def raw_json(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        """Serve the three Yahoo endpoints the bulk loaders call directly."""
        path = url.removeprefix(QUERY1)
        if path.startswith("/v7/finance/quote"):
            self._record("quotes", params["symbols"])
            result = [
                {
                    "symbol": symbol,
                    "longName": self.tickers[symbol]["info"].get("longName"),
                    "exchange": self.tickers[symbol]["info"].get("exchange"),
                    "currency": self.tickers[symbol]["info"].get("currency"),
                    "regularMarketPrice": float(self.tickers[symbol]["daily"]["Close"].iloc[-1]),
                    "regularMarketChangePercent": 1.5,
                    "marketCap": self.tickers[symbol]["info"].get("marketCap"),
                    "sector": self.tickers[symbol]["info"].get("sector"),
                }
                for symbol in params["symbols"].split(",")
                if symbol in self.tickers
            ]
            return {"quoteResponse": {"result": result}}
        symbol = path.rsplit("/", 1)[-1].replace("%5E", "^")
        if symbol not in self.tickers:
            raise Exception("HTTP Error 404: Not Found")
        if path.startswith("/v10/finance/quoteSummary/"):
            self._record("summary", symbol)
            info = self.tickers[symbol]["info"]
            return {
                "quoteSummary": {
                    "result": [
                        {
                            "assetProfile": {"website": info.get("website")},
                            "fundProfile": {"family": info.get("fundFamily")},
                            "quoteType": {"longName": info.get("longName")},
                        }
                    ]
                }
            }
        self._record("chart", symbol)
        frame = self.tickers[symbol]["daily"]
        return {
            "chart": {
                "result": [
                    {
                        "timestamp": [int(stamp.timestamp()) for stamp in frame.index],
                        "indicators": {
                            "quote": [
                                {
                                    "open": frame["Open"].tolist(),
                                    "high": frame["High"].tolist(),
                                    "low": frame["Low"].tolist(),
                                    "close": frame["Close"].tolist(),
                                    "volume": frame["Volume"].tolist(),
                                }
                            ],
                            "adjclose": [{"adjclose": frame["Close"].tolist()}],
                        },
                    }
                ]
            }
        }


class Clock:
    """Replaces waiting: ``sleep`` only moves the clock, so spacing and retries are instant."""

    def __init__(self) -> None:
        self.now = 1_000_000.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def time(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    fake = Clock()
    monkeypatch.setattr("time.monotonic", fake.monotonic)
    monkeypatch.setattr("time.time", fake.time)
    monkeypatch.setattr("time.sleep", fake.sleep)
    monkeypatch.setattr("random.uniform", lambda low, high: 1.0)
    monkeypatch.setattr(
        "equicast_market.providers.yfinance.provider._last_call", None, raising=True
    )
    return fake


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, clock: Clock) -> World:
    fake = World()

    class YfData:
        def get_raw_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
            return fake.raw_json(url, params or {})

    const = types.ModuleType("yfinance.const")
    const._QUERY1_URL_ = QUERY1  # type: ignore[attr-defined]
    data = types.ModuleType("yfinance.data")
    data.YfData = YfData  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "yfinance", fake.module())
    monkeypatch.setitem(sys.modules, "yfinance.const", const)
    monkeypatch.setitem(sys.modules, "yfinance.data", data)
    return fake


@pytest.fixture
def cache_dir(tmp_path: Path) -> Path:
    return tmp_path / "market-cache"


@pytest.fixture
def market(world: World, cache_dir: Path) -> Iterator[Any]:
    """The provider an application would build: Yahoo behind a disk cache."""
    provider = create_provider(Provider.YAHOO_FINANCE, cache_dir)
    yield provider
    provider._cache.close()  # type: ignore[attr-defined]


@pytest.fixture
def make_market(world: World, cache_dir: Path) -> Iterator[Any]:
    """Build more providers on the same cache folder, as a restarted application would."""
    built: list[Any] = []

    def build(ttls: CacheTtls | None = None) -> Any:
        provider = create_provider(Provider.YAHOO_FINANCE, cache_dir, ttls)
        built.append(provider)
        return provider

    yield build
    for provider in built:
        provider._cache.close()
