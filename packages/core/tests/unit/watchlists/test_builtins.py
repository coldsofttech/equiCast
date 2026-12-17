from __future__ import annotations

from datetime import date
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import equicast._addons._loader as addons
from equicast.errors import MarketDataError
from equicast.watchlists import WatchlistQuote, ex_dividends_soon, market_symbols, rank_quotes
from equicast.watchlists._builtins._rank import _pick_movers, _pick_near

if TYPE_CHECKING:
    import pytest


def _row(symbol: str, price: float | None, *trend: float) -> Any:
    return SimpleNamespace(symbol=symbol, price=price, trend=trend)


def test_movers_are_ranked_and_those_that_did_not_move_that_way_are_left_out() -> None:
    rows = [_row("UP", 110, 100, 100), _row("MORE", 130, 100, 100), _row("DOWN", 90, 100, 100)]
    assert _pick_movers(rows, "1w", falling=False, limit=5) == ["MORE", "UP"]
    assert _pick_movers(rows, "1w", falling=True, limit=5) == ["DOWN"]
    assert _pick_movers([_row("NEW", 10)], "1w", falling=False, limit=5) == []


def test_only_securities_near_the_years_high_are_taken_closest_first() -> None:
    rows = [
        _row("AT", 100, 80, 90, 100, 100),
        _row("NEAR", 97, 80, 90, 100, 97),
        _row("FAR", 50, 80, 90, 100, 50),
        _row("SHORT", 100, 100),
        # The high of more than a year ago does not count.
        _row("OLD", 60, 200, *[60] * 52),
    ]
    assert _pick_near(rows, high=True, percent=5, limit=5) == ["AT", "OLD", "NEAR"]


def test_quotes_without_a_change_go_last() -> None:
    quotes = [
        WatchlistQuote("NONE"),
        WatchlistQuote("LOW", change_day_pct=-2),
        WatchlistQuote("HIGH", change_day_pct=3),
    ]
    assert [q.symbol for q in rank_quotes(quotes, "day")] == ["HIGH", "LOW", "NONE"]
    assert [q.symbol for q in rank_quotes(quotes, "day", True)] == ["LOW", "HIGH", "NONE"]


def test_ex_dividend_dates_need_the_addon(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(addons, "_load_addons", dict)
    assert ex_dividends_soon(["AAPL"], lambda _: "", date(2026, 12, 10)) is None


def test_the_addon_is_given_a_lookup_that_leaves_out_what_the_vendor_cannot_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def ex_dividend(symbol: str) -> str:
        if symbol == "DOWN":
            raise MarketDataError("down")
        return "2026-12-20"

    addon = SimpleNamespace(
        ex_dividends_soon=lambda symbols, lookup, today: {s: lookup(s) for s in symbols}
    )
    monkeypatch.setattr(addons, "_load_addons", lambda: {"watchlists": addon})
    found = ex_dividends_soon(["SOON", "DOWN"], ex_dividend, date(2026, 12, 10))
    assert found == {"SOON": "2026-12-20", "DOWN": ""}


def test_global_markets_come_with_their_kinds() -> None:
    symbols = market_symbols()
    assert symbols["^GSPC"] == "INDEX"
    assert len(symbols) == 24
