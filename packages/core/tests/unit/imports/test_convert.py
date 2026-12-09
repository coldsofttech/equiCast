"""Tests for the currency conversion of imported rows."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from equicast_integrations import AveragePriceRow, TradeRow

from equicast._imports._convert import _ConvertPart


def _part(currency: str = "GBP") -> _ConvertPart:
    part = _ConvertPart.__new__(_ConvertPart)
    part._users = SimpleNamespace(find_by_id=lambda _id: SimpleNamespace(currency=currency))  # type: ignore[assignment]
    return part


def _avg(n: int, currency: str | None) -> AveragePriceRow:
    return AveragePriceRow(n, f"T{n}", 1.0, 10.0, currency)


def _trade(n: int, currency: str | None, fx: float | None = None) -> TradeRow:
    return TradeRow(n, "2024-01-02", f"T{n}", "BUY", 1.0, 10.0, currency, fx, None, None, f"k{n}")


def test_convert_finds_rates_and_drops_rows_without_one() -> None:
    rows: list[AveragePriceRow | TradeRow] = [
        _avg(1, "GBP"),
        _avg(2, "USD"),
        _avg(3, "USD"),
        _avg(4, "XXX"),
        _avg(5, None),
    ]
    rates: dict[str, float] = {}
    invalid: list[Any] = []

    kept = _part()._convert(1, rows, invalid, rates, lambda a, b: 0.8 if a == "USD" else None)

    assert [r.row_number for r in kept] == [1, 2, 3, 5]
    assert rates == {"GBP": 1.0, "USD": 0.8}
    assert [i.row_number for i in invalid] == [4]
    assert "XXX to GBP" in invalid[0].reason


def test_convert_trades_applies_the_rate_on_the_trade_date() -> None:
    rows: list[AveragePriceRow | TradeRow] = [
        _avg(1, "USD"),
        _trade(2, None),
        _trade(3, "GBP"),
        _trade(4, "USD", fx=0.5),
        _trade(5, "USD"),
        _trade(6, "USD"),
        _trade(7, "XXX"),
    ]
    invalid: list[Any] = []

    kept = _part()._convert_trades(1, rows, invalid, lambda a, b, d: 0.7 if a == "USD" else None)

    assert [r.row_number for r in kept] == [1, 2, 3, 4, 5, 6]
    assert {r.row_number: r.fx_rate for r in kept if isinstance(r, TradeRow)}[5] == 0.7
    assert [i.row_number for i in invalid] == [7]
    assert "2024-01-02" in invalid[0].reason
