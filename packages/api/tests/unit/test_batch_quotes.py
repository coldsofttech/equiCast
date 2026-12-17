"""Turning batch snapshots into quotes, and the live cache using them."""

from typing import Any

import pytest
from equicast.errors import MarketDataError
from equicast.market import Quote, Snapshot

from equicast_api._live import LiveQuotes
from equicast_api._routers._v1._market._batch_quotes import _quote_of, _quotes_of


class Market:
    """Answers ``snapshots`` batch by batch from a script of lists or errors."""

    def __init__(self, *answers: Any) -> None:
        self.answers = list(answers)
        self.asked: list[list[str]] = []

    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        self.asked.append(symbols)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return list(answer)


def test_a_snapshot_becomes_a_quote_with_the_close_before_it() -> None:
    quote = _quote_of(Snapshot("AAPL", price=110.0, currency="USD", change_percent=10.0))
    assert quote == Quote(
        price=110.0,
        previous_close=pytest.approx(100.0),  # type: ignore[arg-type]
        currency="USD",
    )


def test_a_snapshot_without_a_price_is_no_quote() -> None:
    assert _quote_of(Snapshot("AAPL", currency="USD")) is None


def test_a_snapshot_without_a_change_has_no_previous_close() -> None:
    assert _quote_of(Snapshot("AAPL", price=1.0)).previous_close is None  # type: ignore[union-attr]


def test_quotes_are_keyed_by_the_symbol_in_lower_case() -> None:
    market = Market([Snapshot("AAPL", price=1.0, currency="USD")])
    assert list(
        _quotes_of(
            market,  # type: ignore[arg-type]
            ["aapl"],
            100,
        )
    ) == ["aapl"]


def test_symbols_are_asked_for_in_batches() -> None:
    market = Market([], [], [])
    _quotes_of(
        market,  # type: ignore[arg-type]
        list("ABCDE"),
        2,
    )
    assert market.asked == [["A", "B"], ["C", "D"], ["E"]]


def test_a_failed_batch_is_skipped_while_others_answer() -> None:
    market = Market(MarketDataError("x"), [Snapshot("C", price=1.0)])
    assert list(
        _quotes_of(
            market,  # type: ignore[arg-type]
            list("ABC"),
            2,
        )
    ) == ["c"]


def test_it_raises_when_every_batch_failed() -> None:
    with pytest.raises(MarketDataError):
        _quotes_of(
            Market(MarketDataError("x")),  # type: ignore[arg-type]
            ["A"],
            2,
        )


def test_a_stored_quote_is_not_fetched_again_until_due() -> None:
    fetched: list[tuple[str, str]] = []
    live = LiveQuotes(lambda p, s: fetched.append((p, s)))
    live.watch("p", "AAPL", 5)
    quote = Quote(1.0, None, "USD")
    live.store("p", "aapl", quote)
    assert live.watch("p", "AAPL", 5)[0] == quote
    assert live._watches[("p", "aapl")].due > live._watches[("p", "aapl")].last_seen


def test_due_symbols_are_refreshed_together_per_provider() -> None:
    asked: list[tuple[str, list[str]]] = []

    def many(provider: str, symbols: list[str]) -> dict[str, Quote]:
        asked.append((provider, symbols))
        return {s: Quote(1.0, None, "USD") for s in symbols}

    live = LiveQuotes(lambda p, s: None, many)
    results = live._refresh([("p", "a"), ("p", "b"), ("q", "c")])
    assert asked == [("p", ["a", "b"]), ("q", ["c"])]
    assert all(quote is not None for _, quote in results)


def test_one_due_symbol_is_refreshed_on_its_own() -> None:
    live = LiveQuotes(lambda p, s: Quote(2.0, None, "USD"), lambda p, s: {})
    assert live._refresh([("p", "a")])[0][1] == Quote(2.0, None, "USD")


def test_live_refresh_batches_with_the_size_core_sets(monkeypatch: pytest.MonkeyPatch) -> None:
    import equicast
    from equicast.market import Provider

    from equicast_api._routers._v1._market._batch_quotes import _live_quotes

    market = Market([], [], [])
    monkeypatch.setattr(equicast, "QUOTE_BATCH_SIZE", 2)
    live = _live_quotes(lambda guid, provider: market)  # type: ignore[arg-type,return-value]

    assert live._fetch_many is not None
    live._fetch_many(f"user|{Provider.YAHOO_FINANCE.value}", ["a", "b", "c", "d", "e"])
    assert market.asked == [["a", "b"], ["c", "d"], ["e"]]
