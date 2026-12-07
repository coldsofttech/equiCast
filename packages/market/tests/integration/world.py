"""The fake market, its request log and the fake clock."""

import types
from typing import Any

from .endpoints import raw_json
from .fake_yfinance import fake_module
from .tickers import sample_tickers


class World:
    """The fake market and a log of every request made to it."""

    def __init__(self) -> None:
        self.requests: list[tuple[str, str]] = []
        self.failures: dict[str, int] = {}
        self.outage = False
        self.tickers = sample_tickers()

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
        return fake_module(self)

    def raw_json(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        """Serve the three Yahoo endpoints the bulk loaders call directly."""
        return raw_json(self, url, params)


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
