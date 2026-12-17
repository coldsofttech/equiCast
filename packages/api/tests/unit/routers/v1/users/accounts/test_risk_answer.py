"""Where the risk answer gets each holding's kind, name, category and prices: the market DB."""

from typing import Any

import pytest
from equicast.market import Quote

from equicast_api import _market_sync
from equicast_api._routers._v1._users._accounts._risk_answer import _positions_to_rate


@pytest.fixture
def stored(monkeypatch: pytest.MonkeyPatch) -> dict[str, dict[str, Any]]:
    """Stand in for the market database, and record what was asked of it."""
    data: dict[str, dict[str, Any]] = {
        "quotes": {},
        "kinds": {},
        "categories": {},
        "closes": {},
        "asked": {},
    }

    def categories(symbols: list[str]) -> dict[str, str]:
        data["asked"]["categories"] = symbols
        return data["categories"]

    monkeypatch.setattr(_market_sync, "stored_quotes", lambda symbols: data["quotes"])
    monkeypatch.setattr(_market_sync, "stored_instruments", lambda symbols: data["kinds"])
    monkeypatch.setattr(_market_sync, "stored_fund_categories", categories)
    monkeypatch.setattr(
        _market_sync, "stored_closes", lambda symbols, interval=None: data["closes"]
    )
    return data


def test_the_kind_and_name_come_from_the_stored_instrument(
    stored: dict[str, dict[str, Any]],
) -> None:
    stored["quotes"] = {"AAPL": (Quote(10.0, None, "GBP"), "")}
    stored["kinds"] = {"AAPL": ("EQUITY", "Apple Inc.")}
    positions, unconverted = _positions_to_rate({"AAPL": 100.0}, "GBP")
    assert [(p.quote_type, p.name, p.category) for p in positions] == [("EQUITY", "Apple Inc.", "")]
    assert unconverted == set()
    assert stored["asked"]["categories"] == []


def test_only_a_fund_has_its_category_read(stored: dict[str, dict[str, Any]]) -> None:
    stored["quotes"] = {"VUSA.L": (Quote(10.0, None, "GBp"), "")}
    stored["kinds"] = {"VUSA.L": ("ETF", "Vanguard S&P 500"), "AAPL": ("EQUITY", "Apple")}
    stored["categories"] = {"VUSA.L": "Large Blend"}
    positions, _ = _positions_to_rate({"VUSA.L": 100.0, "AAPL": 50.0}, "GBP")
    assert [(p.symbol, p.category) for p in positions] == [("VUSA.L", "Large Blend"), ("AAPL", "")]
    assert stored["asked"]["categories"] == ["VUSA.L"]


def test_a_symbol_not_stored_yet_has_no_bars_and_no_kind(stored: dict[str, dict[str, Any]]) -> None:
    positions, unconverted = _positions_to_rate({"GONE": 5.0}, "GBP")
    assert [(p.quote_type, p.name, list(p.bars)) for p in positions] == [("", "", [])]
    assert unconverted == set()


def test_a_holding_in_another_currency_without_a_stored_rate_is_unconverted(
    stored: dict[str, dict[str, Any]],
) -> None:
    stored["quotes"] = {"AAPL": (Quote(10.0, None, "USD"), "")}
    stored["closes"] = {"AAPL": (["2024-01-05", "2024-01-12"], [100.0, 101.0])}
    positions, unconverted = _positions_to_rate({"AAPL": 100.0}, "GBP")
    assert unconverted == {"AAPL"}
    assert [r.close for r in positions[0].rates] == [0]
