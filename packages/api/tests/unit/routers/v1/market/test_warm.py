"""Warming the market vendor up once, so the first import preview is not slow."""

from __future__ import annotations

from typing import Any

from equicast_api._routers._v1._market import _warm

_real_warm = _warm._warm_market  # the autouse fixture replaces the module's own with a no-op


class _Search:
    def __init__(self, fail: bool = False) -> None:
        self.asked: list[str] = []
        self.fail = fail

    def quick_search(self, query: str, limit: int) -> list[Any]:
        self.asked.append(query)
        if self.fail:
            raise RuntimeError("down")
        return []


class _Workspace:
    def __init__(self, search: _Search) -> None:
        self.search = search

    def market_search(self, provider: Any) -> _Search:
        return self.search


def _use(monkeypatch: Any, search: _Search) -> None:
    import equicast

    from equicast_api._routers._v1._market import _common

    monkeypatch.setattr(_warm, "_warmed", False)
    _common._shared_workspace.cache_clear()
    monkeypatch.setattr(equicast.Workspace, "shared", staticmethod(lambda: _Workspace(search)))


def test_the_vendor_is_searched_once_however_often_it_is_asked(monkeypatch: Any) -> None:
    search = _Search()
    _use(monkeypatch, search)
    _real_warm()
    _real_warm()
    assert len(search.asked) == 1


def test_a_failed_warm_up_is_not_raised(monkeypatch: Any) -> None:
    search = _Search(fail=True)
    _use(monkeypatch, search)
    _real_warm()
    assert search.asked == ["AAPL"]


def test_signing_in_warms_the_vendor_up(client: Any, make_user: Any, monkeypatch: Any) -> None:
    called: list[bool] = []
    monkeypatch.setattr(_warm, "_warm_market", lambda: called.append(True))
    make_user()
    assert called == [True]
