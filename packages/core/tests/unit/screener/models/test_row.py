import dataclasses

import pytest

from equicast.screener._models import (
    ScreenerPage,
    ScreenerRow,
)


def _row(**changes: object) -> ScreenerRow:
    values: dict[str, object] = {
        "symbol": "AAPL",
        "name": "Apple",
        "instrument_type": "EQUITY",
        "exchange": "NMS",
        "region": "US",
        "currency": "USD",
        "price": 1.0,
        "change_percent": 0.5,
        "market_cap_usd": 2.0,
        "pe_ratio": 3.0,
        "dividend_yield": 0.1,
    }
    return ScreenerRow(**{**values, **changes})  # type: ignore[arg-type]


def test_screener_row_defaults() -> None:
    row = _row()

    assert row.cagr is None
    assert row.website == ""
    assert row.trend == ()


def test_screener_row_allows_missing_figures() -> None:
    row = _row(price=None, change_percent=None, market_cap_usd=None, pe_ratio=None)

    assert row.price is None
    assert row.pe_ratio is None


def test_screener_page_holds_rows_and_total() -> None:
    rows = (_row(), _row(symbol="MSFT"))

    page = ScreenerPage(rows=rows, total=40)

    assert page.rows == rows
    assert page.total == 40


@pytest.mark.parametrize(
    "instance",
    [_row(), ScreenerPage(rows=(), total=0)],
)
def test_rows_and_pages_are_frozen(instance: object) -> None:
    field = dataclasses.fields(instance)[0].name  # type: ignore[arg-type]

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, field, "changed")
