"""A busy database costs a later fetch, never a failed page."""

import datetime as dt

import pytest
from sqlalchemy.exc import OperationalError

from equicast.market._cache import CachedProvider
from equicast.market._models import PriceBar

from .fakes import FakeProvider


def _busy(*_args: object, **_kwargs: object) -> None:
    raise OperationalError("INSERT", {}, Exception("database is locked"))


def test_history_is_returned_when_the_database_is_locked(
    cached: CachedProvider, vendor: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    bar = PriceBar(dt.date(2026, 1, 2), 1.0, 2.0, 0.5, 1.5, 10.0)
    vendor.results["history"] = [bar]
    monkeypatch.setattr(cached._shared._store, "_save_bars", _busy)
    assert cached.history("AAPL") == [bar]


def test_a_stored_list_is_returned_when_the_database_is_locked(
    cached: CachedProvider, vendor: FakeProvider, monkeypatch: pytest.MonkeyPatch
) -> None:
    vendor.results["news"] = []
    monkeypatch.setattr(cached._shared._store, "_save_document", _busy)
    assert cached.news("AAPL") == []
