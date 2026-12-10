from dataclasses import replace
from types import SimpleNamespace

import pytest
from sqlalchemy import column, literal
from sqlalchemy.dialects import sqlite

from equicast.screener._config import _settings
from equicast.screener._models import ScreenerRow
from equicast.screener._store import _statements
from equicast.screener._store._chart import _encode_chart
from equicast.screener._store._statements import (
    _delete_instruments,
    _like_pattern,
    _listing_wins,
    _to_row,
    _update_instruments,
)


def _sql(statement: object) -> str:
    return str(statement.compile(dialect=sqlite.dialect()))  # type: ignore[attr-defined]


def _record(**changes: object) -> SimpleNamespace:
    values: dict[str, object] = {
        "symbol": "AAPL",
        "name": "Apple",
        "type": "EQUITY",
        "exchange": "NMS",
        "region": "US",
        "currency": "USD",
        "price": 1.0,
        "change_percent": 0.5,
        "market_cap_usd": 2.0,
        "pe_ratio": 3.0,
        "dividend_yield": 0.1,
        "cagr": 4.0,
        "avg_volume": 5.0,
        "volatility": 6.0,
        "expiry": 7.0,
        "website": "https://apple.example",
        "chart": _encode_chart([1.0, 2.5, 3.0]),
    }
    return SimpleNamespace(**{**values, **changes})


def test_website_types_come_from_the_settings() -> None:
    assert tuple(_settings()["profile"]["website_types"]) == _statements.WEBSITE_TYPES


def test_columns_are_the_ones_a_row_is_built_from() -> None:
    names = [c.name for c in _statements.COLUMNS]

    assert names == [
        "symbol",
        "name",
        "type",
        "exchange",
        "region",
        "currency",
        "price",
        "change_percent",
        "market_cap_usd",
        "pe_ratio",
        "dividend_yield",
        "cagr",
        "avg_volume",
        "volatility",
        "expiry",
        "website",
        "chart",
    ]


def test_sorts_name_the_columns_a_screen_can_sort_on() -> None:
    assert {name: column.name for name, column in _statements.SORTS.items()} == {
        "market_cap": "market_cap_usd",
        "dividend_yield": "dividend_yield",
        "price": "price",
        "change": "change_percent",
        "cagr": "cagr",
        "volume": "avg_volume",
        "volatility": "volatility",
        "expiry": "expiry",
        "symbol": "symbol",
        "name": "name",
    }


def test_constants_are_built_once_and_then_cached_on_the_module() -> None:
    first = _statements.COLUMNS

    assert _statements.COLUMNS is first
    assert vars(_statements)["COLUMNS"] is first


def test_unknown_module_attributes_are_rejected() -> None:
    with pytest.raises(AttributeError, match="no attribute 'missing'"):
        _statements.missing  # noqa: B018


def test_to_row_copies_the_record() -> None:
    row = _to_row(_record())
    assert row.trend == pytest.approx((1.0, 2.5, 3.0), abs=1e-4)
    assert replace(row, trend=(1.0, 2.5, 3.0)) == ScreenerRow(
        symbol="AAPL",
        name="Apple",
        instrument_type="EQUITY",
        exchange="NMS",
        region="US",
        currency="USD",
        price=1.0,
        change_percent=0.5,
        market_cap_usd=2.0,
        pe_ratio=3.0,
        dividend_yield=0.1,
        cagr=4.0,
        avg_volume=5.0,
        volatility=6.0,
        expiry=7.0,
        website="https://apple.example",
        trend=(1.0, 2.5, 3.0),
    )


@pytest.mark.parametrize("chart", [None, b""])
def test_to_row_reads_a_missing_chart_as_empty(chart: bytes | None) -> None:
    assert _to_row(_record(chart=chart)).trend == ()


@pytest.mark.parametrize(
    ("text", "pattern"),
    [
        ("apple", "%apple%"),
        ("50%", "%50\\%%"),
        ("a_b", "%a\\_b%"),
        ("a\\b", "%a\\\\b%"),
    ],
)
def test_like_pattern_escapes_the_wildcards(text: str, pattern: str) -> None:
    assert _like_pattern(text) == pattern


def test_update_instruments_targets_the_instruments_table() -> None:
    assert _sql(_update_instruments().values(price=1.0)).startswith("UPDATE instruments SET")


def test_delete_instruments_targets_the_instruments_table() -> None:
    assert _sql(_delete_instruments()).startswith("DELETE FROM instruments")


def test_listing_wins_chooses_between_the_listing_and_the_stored_value() -> None:
    sql = _sql(_listing_wins(literal("given"), column("current")))

    assert "CASE WHEN" in sql
    assert "instruments.identity_at IS NULL" in sql
