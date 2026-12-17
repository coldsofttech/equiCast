"""Batch prices and the faster history pacing, through the whole stack against the fake vendor."""

import threading
from typing import Any

from equicast import Valuer

from .world import Clock, World


def test_a_snapshot_says_what_kind_of_instrument_it_is(market: Any) -> None:
    kinds = {s.symbol: s.quote_type for s in market.snapshots(["AAPL", "VTI"])}
    assert kinds == {"AAPL": "EQUITY", "VTI": "ETF"}


def test_a_batch_of_symbols_is_one_vendor_request(market: Any, world: World) -> None:
    market.snapshots(["AAPL", "VTI", "SAP.DE"])
    assert world.count("quotes") == 1


def _quotes_of(market: Any) -> Any:
    def quotes_of(symbols: list[str]) -> dict[str, tuple[float, str] | None]:
        return {
            s.symbol: (s.price, s.currency)
            for s in market.snapshots(symbols)
            if s.price is not None
        }

    return quotes_of


def test_valuing_with_a_batch_asks_the_vendor_once_and_uses_the_batch_prices(
    market: Any, world: World
) -> None:
    symbols = ["AAPL", "VTI"]
    valuer = Valuer(lambda symbol: None, "USD", _quotes_of(market))
    valuer.warm(symbols)

    assert world.count("quotes") == 1
    assert world.count("info") == 0
    for snapshot in market.snapshots(symbols):
        assert valuer.price(snapshot.symbol) == snapshot.price


def test_a_symbol_the_batch_leaves_out_stays_unpriced(market: Any) -> None:
    valuer = Valuer(lambda symbol: None, "USD", _quotes_of(market))
    valuer.warm(["AAPL", "NOPE"])
    assert valuer.price("AAPL") is not None
    assert valuer.price("NOPE") is None


def test_many_threads_fetching_history_all_get_their_bars(market: Any, world: World) -> None:
    symbols = ["AAPL", "VTI", "SAP.DE"] * 6
    answers: list[Any] = []
    lock = threading.Lock()

    def fetch(symbol: str) -> None:
        bars = market.history(symbol)
        with lock:
            answers.append((symbol, len(bars)))

    threads = [threading.Thread(target=fetch, args=(s,)) for s in symbols]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(answers) == len(symbols)
    assert all(count > 0 for _, count in answers)


def test_history_requests_are_spaced_a_tenth_of_a_second_apart(
    market: Any, world: World, clock: Clock
) -> None:
    for symbol in ("AAPL", "VTI", "SAP.DE"):
        market.history(symbol)
    spacing = [s for s in clock.sleeps if abs(s - 0.1) < 1e-6]
    assert len(spacing) == 2
    assert not [s for s in clock.sleeps if abs(s - 0.5) < 1e-6]


def test_history_and_prices_are_paced_separately(market: Any, clock: Clock) -> None:
    market.snapshots(["AAPL"])
    market.history("AAPL")
    market.snapshots(["VTI"])
    # The history call did not wait for the price call's half second, and the second price call
    # waited only for the first, not for the history in between.
    assert [s for s in clock.sleeps if abs(s - 0.1) < 1e-6] == []
    assert len([s for s in clock.sleeps if abs(s - 0.5) < 1e-6]) == 1
