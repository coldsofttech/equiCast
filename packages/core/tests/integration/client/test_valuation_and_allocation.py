"""Valuing holdings and pies from live prices, then weighing them by sector and group."""

from __future__ import annotations

from typing import Any

import pytest

from equicast import Valuer, by_group, by_sector, total_of, weighted_rates

_QUOTES = {
    "AAPL": (200.0, "USD"),
    "VOD.L": (70.0, "GBp"),
    "VWRL.L": (100.0, "GBP"),
    "USDGBP=X": (0.8, "GBP"),
}


def _quote_of(symbol: str) -> tuple[float, str] | None:
    return _QUOTES.get(symbol)


@pytest.fixture
def valuer() -> Valuer:
    valuer = Valuer(_quote_of, "gbp")
    valuer.warm(["AAPL", "VOD.L", "VWRL.L", "NOPE"])
    return valuer


def test_prices_are_brought_into_the_users_currency(valuer: Valuer) -> None:
    assert valuer.currency == "GBP"
    assert valuer.price("AAPL") == pytest.approx(160.0)
    assert valuer.price("VOD.L") == pytest.approx(0.70)
    assert valuer.price("VWRL.L") == pytest.approx(100.0)
    assert valuer.price("NOPE") is None


def test_session_holdings_are_valued_and_summed(session: Any, valuer: Valuer) -> None:
    account = session.accounts.create("ISA", "ISA")
    session.holdings.add(account.id, "AAPL", quantity=10, average_price=100)
    session.holdings.add(account.id, "VWRL.L", quantity=5, average_price=90)
    session.holdings.add(account.id, "NOPE", quantity=2, average_price=50)

    valuations = [valuer.value(h) for h in session.holdings.list(account.id)]

    assert valuations[0].value == pytest.approx(1600)
    assert valuations[0].profit == pytest.approx(600)
    assert valuations[0].profit_pct == pytest.approx(60)
    assert valuations[2].price is None
    assert valuations[2].value == valuations[2].cost == 100
    total = total_of(valuations)
    assert total.cost == pytest.approx(1000 + 450 + 100)
    assert total.value == pytest.approx(1600 + 500 + 100)


def test_a_foreign_holding_reports_its_base_currency_cost(valuer: Valuer) -> None:
    base = valuer.base_of("AAPL", 100.0, bought=(10, 1500.0, "USD"))

    assert base is not None
    assert (base.currency, base.price, base.average_price) == ("USD", 200.0, 150.0)
    assert base.approximate is False
    assert valuer.base_of("VWRL.L", 90.0) is None


def test_allocation_of_a_valued_portfolio(session: Any, valuer: Valuer) -> None:
    account = session.accounts.create("ISA", "ISA")
    session.holdings.add(account.id, "AAPL", quantity=10, average_price=100)
    session.holdings.add(account.id, "VWRL.L", quantity=5, average_price=90)
    session.holdings.add(account.id, "VOD.L", quantity=100, average_price=0.5)
    values = {h.ticker: valuer.value(h).value for h in session.holdings.list(account.id)}
    classes = {"AAPL": ("Technology", "Hardware"), "VOD.L": ("Telecom", "")}

    sectors = by_sector(values, classes)
    groups = by_group(values, {"AAPL": "Equity", "VOD.L": "Equity", "VWRL.L": "ETF"})
    ordered = by_group(values, {"AAPL": "Equity", "VWRL.L": "ETF"}, order=["ETF", "Equity"])

    assert [s.name for s in sectors] == ["Technology", "Other", "Telecom"]
    assert sum(s.percent for s in sectors) == pytest.approx(100)
    assert sectors[0].industries[0].name == "Hardware"
    assert [g.name for g in groups] == ["Equity", "ETF"]
    assert [g.name for g in ordered][:2] == ["ETF", "Equity"]


def test_weighted_rates_ignore_symbols_without_history() -> None:
    values = {"A": 75.0, "B": 25.0, "C": 0.0}
    rates: dict[str, dict[int, float | None]] = {"A": {1: 0.10, 5: None}, "B": {1: 0.20, 5: 0.30}}

    blended = weighted_rates(values, rates)

    assert blended[1] == pytest.approx(0.125)
    assert blended[5] is None  # B alone covers only a quarter of the value
