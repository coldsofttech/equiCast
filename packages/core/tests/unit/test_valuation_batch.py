"""Pricing many symbols with one request per batch."""

import pytest

from equicast import Valuer
from equicast.holdings import _valuation as module


class Batches:
    """A batch lookup that records the batches asked for and answers from ``prices``."""

    def __init__(self, prices: dict[str, tuple[float, str]]) -> None:
        self.prices = prices
        self.batches: list[list[str]] = []

    def __call__(self, symbols: list[str]) -> dict[str, tuple[float, str] | None]:
        self.batches.append(list(symbols))
        return {s: self.prices[s] for s in symbols if s in self.prices}


def _never(symbol: str) -> tuple[float, str] | None:
    raise AssertionError(f"asked for {symbol} on its own")


def test_symbols_are_priced_in_one_batch() -> None:
    batches = Batches({"AAPL": (10.0, "GBP"), "MSFT": (20.0, "GBP")})
    valuer = Valuer(_never, "GBP", batches)
    valuer.warm(["AAPL", "MSFT"])
    assert batches.batches == [["AAPL", "MSFT"]]
    assert valuer.price("AAPL") == 10.0
    assert valuer.price("MSFT") == 20.0


def test_a_symbol_the_batch_leaves_out_stays_unpriced() -> None:
    valuer = Valuer(_never, "GBP", Batches({"AAPL": (10.0, "GBP")}))
    valuer.warm(["AAPL", "NOPE"])
    assert valuer.price("NOPE") is None
    assert valuer.position("NOPE", 2, 5.0).value == 10.0


def test_a_long_list_is_split_into_batches(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, "QUOTE_BATCH_SIZE", 2)
    batches = Batches(dict.fromkeys("ABCDE", (1.0, "GBP")))
    Valuer(_never, "GBP", batches).warm(list("ABCDE"))
    assert sorted(map(len, batches.batches)) == [1, 2, 2]


def test_exchange_rates_come_in_a_second_batch() -> None:
    batches = Batches({"AAPL": (100.0, "USD"), "USDGBP=X": (0.8, "GBP")})
    valuer = Valuer(_never, "GBP", batches)
    valuer.warm(["AAPL"])
    assert batches.batches == [["AAPL"], ["USDGBP=X"]]
    assert valuer.price("AAPL") == pytest.approx(80.0)


def test_a_symbol_is_only_asked_for_once() -> None:
    batches = Batches({"AAPL": (10.0, "GBP")})
    valuer = Valuer(_never, "GBP", batches)
    valuer.warm(["AAPL", "AAPL"])
    valuer.warm(["AAPL"])
    assert batches.batches == [["AAPL"]]


def test_a_failed_batch_leaves_its_symbols_unpriced() -> None:
    def broken(symbols: list[str]) -> dict[str, tuple[float, str] | None]:
        raise RuntimeError("down")

    valuer = Valuer(_never, "GBP", broken)
    valuer.warm(["AAPL"])
    assert valuer.price("AAPL") is None


def test_without_a_batch_lookup_each_symbol_is_asked_for_on_its_own() -> None:
    asked: list[str] = []

    def one(symbol: str) -> tuple[float, str] | None:
        asked.append(symbol)
        return (1.0, "GBP")

    Valuer(one, "GBP").warm(["A", "B"])
    assert sorted(asked) == ["A", "B"]
