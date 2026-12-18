"""The page's lookups answer from what the market sync stored."""

import datetime as dt

import pytest

from equicast.market._cache import CachedProvider
from equicast.market._models import Dividend, EarningsEvent, NewsArticle, PriceBar, SplitEvent

from .fakes import FakeProvider


def _stored(provider: CachedProvider) -> object:
    return provider._shared._store


def test_history_stored_by_the_sync_is_read_without_asking_the_vendor(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    store: object = _stored(cached)
    bar = PriceBar(dt.date(2026, 1, 2), 1.0, 2.0, 0.5, 1.5, 10.0)
    store._save_bars("AAPL", [bar])  # type: ignore[attr-defined]
    store._succeeded("AAPL", "bars_full", "2999-01-01T00:00:00+00:00")  # type: ignore[attr-defined]
    assert cached.history("aapl") == [bar]
    assert vendor.count("history") == 0


def test_only_recent_bars_stored_are_not_taken_for_the_full_history(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    store: object = _stored(cached)
    bar = PriceBar(dt.date(2026, 1, 2), 1.0, 2.0, 0.5, 1.5, 10.0)
    store._save_bars("AAPL", [bar])  # type: ignore[attr-defined]
    store._succeeded("AAPL", "bars_recent", "2999-01-01T00:00:00+00:00")  # type: ignore[attr-defined]
    vendor.results["history"] = [bar, bar]
    cached.history("AAPL")
    assert vendor.count("history") == 1


def test_documents_stored_by_the_sync_come_back_as_models(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    store: object = _stored(cached)
    article = NewsArticle("T", "P", "https://x", dt.datetime(2026, 3, 2, 12, tzinfo=dt.UTC))
    events = [EarningsEvent(dt.date(2026, 4, 1), 1.0), SplitEvent(dt.date(2026, 5, 1), 4.0)]
    dividends = [Dividend(dt.date(2026, 2, 1), 0.5)]
    store._save_document("AAPL", "news", [article])  # type: ignore[attr-defined]
    store._save_document("AAPL", "events", events)  # type: ignore[attr-defined]
    store._save_document("AAPL", "dividends", dividends)  # type: ignore[attr-defined]
    assert cached.news("AAPL") == [article]
    assert cached.events("AAPL") == events
    assert cached.dividends("AAPL") == dividends
    assert vendor.calls == []


def test_what_the_vendor_gave_is_stored_for_the_sync_to_find(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    store: object = _stored(cached)
    vendor.results["dividends"] = [Dividend(dt.date(2026, 2, 1), 0.5)]
    cached.dividends("AAPL")
    assert store._document("AAPL", "dividends") is not None  # type: ignore[attr-defined]
    assert store._states(["AAPL"])[("AAPL", "dividends")][0]  # type: ignore[attr-defined]


def test_a_recent_market_state_stored_by_the_sync_is_read_without_the_vendor(
    cached: CachedProvider, vendor: FakeProvider
) -> None:
    store: object = _stored(cached)
    store._save_document("AAPL", "market_state", True)  # type: ignore[attr-defined]
    assert cached.market_open("aapl") is True
    assert vendor.count("market_open") == 0


def test_a_market_state_older_than_two_refreshes_is_asked_again(
    cached: CachedProvider, vendor: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    store: object = _stored(cached)
    store._save_document("AAPL", "market_state", True)  # type: ignore[attr-defined]
    monkeypatch.setattr(
        "equicast.market._sync._settings._intervals",
        lambda minutes=None: {"market_state": dt.timedelta(seconds=-1)},
    )
    vendor.results["market_open"] = False
    assert cached.market_open("AAPL") is False
    assert vendor.count("market_open") == 1
