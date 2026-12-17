"""Pricing a list of symbols from the live cache first, and the rest in one batch."""

from typing import Any

from equicast.errors import MarketDataError
from equicast.market import Quote, Snapshot

from equicast_api._routers._v1._users._accounts._valuation import _quotes_of


class Live:
    """A live cache that answers from ``kept`` and records what is stored."""

    def __init__(self, kept: dict[str, Quote]) -> None:
        self.kept = kept
        self.stored: list[tuple[str, str, Quote]] = []

    def watch(self, key: str, symbol: str, minutes: int) -> tuple[Quote | None, Any]:
        return self.kept.get(symbol), None

    def store(self, key: str, symbol: str, quote: Quote) -> None:
        self.stored.append((key, symbol, quote))


class Market:
    def __init__(self, answer: list[Snapshot] | Exception) -> None:
        self.answer = answer
        self.asked: list[list[str]] = []

    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        self.asked.append(symbols)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def test_a_symbol_in_the_live_cache_is_not_asked_for_again() -> None:
    live = Live({"AAPL": Quote(10.0, None, "USD")})
    market = Market([Snapshot("KO", price=5.0, currency="USD")])
    found = _quotes_of(live, market, "k", 5)(["AAPL", "KO"])  # type: ignore[arg-type]
    assert found == {"AAPL": (10.0, "USD"), "KO": (5.0, "USD")}
    assert market.asked == [["KO"]]


def test_a_symbol_priced_in_the_batch_is_stored_for_the_next_request() -> None:
    live = Live({})
    market = Market([Snapshot("KO", price=5.0, currency="USD")])
    _quotes_of(live, market, "k", 5)(["KO"])  # type: ignore[arg-type]
    assert [(key, symbol) for key, symbol, _ in live.stored] == [("k", "KO")]


def test_nothing_is_asked_for_when_everything_is_cached() -> None:
    market = Market([])
    _quotes_of(Live({"A": Quote(1.0, None, "GBP")}), market, "k", 5)(["A"])  # type: ignore[arg-type]
    assert market.asked == []


def test_a_symbol_the_batch_leaves_out_is_unpriced() -> None:
    found = _quotes_of(Live({}), Market([]), "k", 5)(["GONE"])  # type: ignore[arg-type]
    assert found == {}


def test_a_failed_batch_leaves_the_cached_prices() -> None:
    live = Live({"A": Quote(1.0, None, "GBP")})
    found = _quotes_of(live, Market(MarketDataError("down")), "k", 5)(["A", "B"])  # type: ignore[arg-type]
    assert found == {"A": (1.0, "GBP")}
