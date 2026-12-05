import dataclasses

import pytest

from equicast_screener import models
from equicast_screener.models import (
    Listing,
    Lookup,
    Scope,
    ScopeRule,
    ScreenerPage,
    ScreenerRow,
    ScreenFilter,
    SyncStatus,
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


def _status(**changes: object) -> SyncStatus:
    values: dict[str, object] = {
        "state": "idle",
        "done": 0,
        "total": 0,
        "last_completed": None,
        "refresh_mode": "daily",
        "ready": 0,
    }
    return SyncStatus(**{**values, **changes})  # type: ignore[arg-type]


def test_package_exports_every_model() -> None:
    assert models.__all__ == [
        "Listing",
        "Lookup",
        "Scope",
        "ScopeImpact",
        "ScopeOptions",
        "ScopeRule",
        "ScreenFilter",
        "ScreenerPage",
        "ScreenerRow",
        "SyncStatus",
    ]


@pytest.mark.parametrize(
    "instance",
    [
        ScreenFilter(),
        Listing("A", "Name", "EQUITY"),
        Lookup("A", website=True, growth=False),
        _row(),
        ScreenerPage(rows=(), total=0),
        _status(),
    ],
)
def test_models_are_frozen(instance: object) -> None:
    field = dataclasses.fields(instance)[0].name  # type: ignore[arg-type]

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, field, "changed")


def test_screen_filter_defaults() -> None:
    screen = ScreenFilter()

    assert screen.instrument_type == "EQUITY"
    assert screen.sort == "market_cap"
    assert screen.ascending is False
    assert screen.include_duplicates is False
    assert (screen.offset, screen.size) == (0, 25)


def test_screen_filter_leaves_bounds_unset() -> None:
    screen = ScreenFilter()

    unset = [
        f.name
        for f in dataclasses.fields(screen)
        if f.name
        not in {"instrument_type", "include_duplicates", "sort", "ascending", "offset", "size"}
    ]
    assert all(getattr(screen, name) is None for name in unset)


def test_screen_filter_equal_when_same_values() -> None:
    assert ScreenFilter(region="US", size=10) == ScreenFilter(region="US", size=10)
    assert ScreenFilter(region="US") != ScreenFilter(region="GB")


def test_screen_filter_is_hashable() -> None:
    assert len({ScreenFilter(), ScreenFilter()}) == 1


def test_listing_defaults() -> None:
    listing = Listing("AAPL", "Apple", "EQUITY")

    assert (listing.exchange, listing.region, listing.currency) == ("", "", "")


def test_lookup_assumes_market_cap_is_known() -> None:
    assert Lookup("AAPL", website=True, growth=True).sized is True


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


def test_sync_status_defaults() -> None:
    status = _status()

    assert status.error == ""
    assert status.rate_limited is False
    assert status.resume_in == 0
    assert status.phase == "prices"
    assert (status.threads, status.max_threads) == (0, 1)


def test_dataclasses_replace_returns_a_changed_copy() -> None:
    status = _status()

    running = dataclasses.replace(status, state="running", done=3)

    assert (running.state, running.done) == ("running", 3)
    assert status.state == "idle"


def test_a_scope_covers_the_selected_rules_unless_everything_is_chosen() -> None:
    assert Scope() == Scope(everything=False, rules=(), limit=None)
    assert Scope(rules=(ScopeRule("region", ("us",)),)).rules[0].values == ("us",)
