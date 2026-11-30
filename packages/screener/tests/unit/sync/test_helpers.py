import os
from datetime import date, timedelta

import pytest
from equicast_market import PriceBar

from equicast_screener.listings import catalog
from equicast_screener.models import Lookup
from equicast_screener.sync import helpers
from equicast_screener.sync.helpers import all_listings, max_threads, outside_in, weekly_closes
from equicast_screener.sync.settings import LOOKUP_CHUNK


def _bar(day: date, close: float) -> PriceBar:
    return PriceBar(day, close, close, close, close, 1.0)


def _lookups(count: int, *, sized: bool = True) -> list[Lookup]:
    return [Lookup(f"S{n}", website=True, growth=True, sized=sized) for n in range(count)]


def _symbols(items: list[Lookup]) -> list[str]:
    return [item.symbol for item in items]


def test_max_threads_is_one_per_processor() -> None:
    assert max_threads() == (os.cpu_count() or 1)


def test_max_threads_is_at_least_one(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(os, "cpu_count", lambda: None)

    assert max_threads() == 1


def test_weekly_closes_of_no_prices_is_empty() -> None:
    assert weekly_closes([]) == []


def test_weekly_closes_keeps_the_last_close_of_each_week() -> None:
    monday = date(2026, 11, 2)
    bars = [_bar(monday + timedelta(days=n), float(n)) for n in range(14)]  # two full weeks

    assert weekly_closes(bars) == [6.0, 13.0]


def test_weekly_closes_drops_what_is_older_than_a_year() -> None:
    latest = date(2026, 11, 27)
    bars = [_bar(latest - timedelta(days=400), 1.0), _bar(latest - timedelta(days=30), 2.0)]
    bars.append(_bar(latest, 3.0))

    assert weekly_closes(bars) == [2.0, 3.0]


def test_weekly_closes_come_oldest_first() -> None:
    latest = date(2026, 11, 27)
    bars = [_bar(latest - timedelta(weeks=n), float(10 - n)) for n in (3, 2, 1, 0)]

    assert weekly_closes(bars) == [7.0, 8.0, 9.0, 10.0]


def test_outside_in_goes_from_both_ends_inwards() -> None:
    assert _symbols(outside_in(_lookups(6), size=2)) == ["S0", "S1", "S4", "S5", "S2", "S3"]


def test_outside_in_with_a_short_list_keeps_the_order() -> None:
    assert _symbols(outside_in(_lookups(3), size=5)) == ["S0", "S1", "S2"]


def test_outside_in_puts_those_of_no_known_size_last() -> None:
    due = [*_lookups(2), Lookup("NOSIZE", website=True, growth=True, sized=False)]

    assert _symbols(outside_in(due, size=1)) == ["S0", "S1", "NOSIZE"]


def test_outside_in_uses_the_configured_chunk_by_default() -> None:
    due = _lookups(LOOKUP_CHUNK * 3)

    assert outside_in(due) == outside_in(due, size=LOOKUP_CHUNK)


def test_outside_in_of_nothing_is_nothing() -> None:
    assert outside_in([]) == []


def test_all_listings_are_the_catalogs(monkeypatch: pytest.MonkeyPatch) -> None:
    sentinel = [object()]
    monkeypatch.setattr(catalog, "all_listings", lambda: sentinel)

    assert helpers.all_listings() is sentinel
    assert all_listings() is sentinel
