"""Tests for valuing positions in the user's currency."""

from __future__ import annotations

import time
from types import SimpleNamespace
from typing import Any

import pytest

from equicast.holdings._valuation import Valuation, Valuer, total_of

_QUOTES: dict[str, tuple[float, str]] = {
    "AAPL": (100.0, "USD"),
    "USDGBP=X": (0.8, "GBP"),
    "VOD": (200.0, "GBp"),
    "LOCAL": (5.0, "GBP"),
    "NOCUR": (7.0, ""),
}


def _valuer() -> Valuer:
    return Valuer(lambda symbol: _QUOTES.get(symbol), "gbp")


def test_valuation_profit_and_percentage() -> None:
    assert Valuation(100, 150).profit == 50
    assert Valuation(100, 150).profit_pct == 50
    assert Valuation(0, 10).profit_pct == 0.0


def test_total_of_sums_cost_and_value() -> None:
    assert total_of([Valuation(1, 2), Valuation(3, 4)]) == Valuation(4, 6)


def test_price_converts_minor_and_foreign_currencies() -> None:
    valuer = _valuer()

    assert valuer.currency == "GBP"
    assert valuer.price("AAPL") == 80.0
    assert valuer.price("VOD") == 2.0
    assert valuer.price("NOCUR") == 7.0
    assert valuer.price("MISSING") is None
    assert valuer.quoted_currency("AAPL") == "USD"
    assert valuer.quoted_currency("NOCUR") == "GBP"
    assert valuer.quoted_currency("MISSING") is None


def test_price_is_unknown_without_an_exchange_rate() -> None:
    valuer = Valuer(lambda s: (1.0, "USD") if s == "X" else None, "GBP")

    assert valuer.price("X") is None


def test_warm_fetches_prices_and_rates_once() -> None:
    calls: list[str] = []

    def quote_of(symbol: str) -> tuple[float, str] | None:
        calls.append(symbol)
        return _QUOTES.get(symbol)

    valuer = Valuer(quote_of, "GBP")
    valuer.warm(["AAPL", "AAPL", "LOCAL"])
    valuer.warm(["AAPL"])

    assert sorted(calls) == ["AAPL", "LOCAL", "USDGBP=X"]
    assert valuer.price("AAPL") == 80.0


def test_warm_leaves_failures_unknown() -> None:
    def quote_of(symbol: str) -> tuple[float, str] | None:
        raise RuntimeError("down")

    valuer = Valuer(quote_of, "GBP")
    valuer.warm(["AAPL"])

    assert valuer.price("AAPL") is None


def test_warm_leaves_slow_quotes_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("equicast.holdings._valuation._WAIT_SECONDS", 0.01)

    def slow(symbol: str) -> tuple[float, str]:
        time.sleep(0.2)
        return 1.0, "GBP"

    valuer = Valuer(slow, "GBP")
    valuer.warm(["SLOW"])

    assert valuer.price("SLOW") is None


def test_base_of_uses_what_the_buys_paid_or_todays_rate() -> None:
    valuer = _valuer()

    paid = valuer.base_of("AAPL", 90.0, (2.0, 150.0, "USD"))
    approx = valuer.base_of("AAPL", 80.0)

    assert paid is not None
    assert approx is not None
    assert (paid.currency, paid.price, paid.average_price, paid.approximate) == (
        "USD", 100.0, 75.0, False,
    )  # fmt: skip
    assert approx.approximate is True
    assert approx.average_price == 100.0
    assert valuer.base_of("LOCAL", 1.0) is None
    assert valuer.base_of("MISSING", 1.0) is None


def test_base_is_unknown_without_a_rate() -> None:
    valuer = Valuer(lambda s: (1.0, "USD") if s == "X" else None, "GBP")

    assert valuer.base_of("X", 1.0) is None


def test_value_falls_back_to_cost_when_price_unknown() -> None:
    valuer = _valuer()
    known: Any = SimpleNamespace(ticker="AAPL", quantity=2.0, average_price=50.0)
    unknown: Any = SimpleNamespace(ticker="MISSING", quantity=2.0, average_price=50.0)

    assert valuer.value(known) == Valuation(100.0, 160.0, 80.0)
    assert valuer.value(unknown) == Valuation(100.0, 100.0)
    assert valuer.base(known) is not None
