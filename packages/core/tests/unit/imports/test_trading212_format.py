"""The newer Trading 212 export: ``Time (UTC)``, a ``Notes`` column and no result columns."""

from __future__ import annotations

from pathlib import Path

from equicast.integrations import PROVIDERS, TradeRow

FIXTURES = Path(__file__).resolve().parents[5] / "tests" / "fixtures" / "imports" / "trading212"


def test_the_utc_export_is_read() -> None:
    with (FIXTURES / "trading212-2025-utc.csv").open("rb") as file:
        result = PROVIDERS["trading212"].parse(file)

    assert [
        (row.ticker, row.no_of_shares, row.price)
        for row in result.rows
        if isinstance(row, TradeRow)
    ] == [
        ("VUSA", 2.0, 70.5),
        ("AAPL", 1.5, 200.0),
    ]
    assert not result.invalid_rows
    assert result.skipped == {"Deposit": 1}
