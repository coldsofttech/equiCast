"""How a screener row is built from the store's figures."""

from typing import TYPE_CHECKING, Any

import pytest
from equicast.screener import ScreenerPage, ScreenerRow, ScreenFilter

from equicast_api._routers._v1._market._common import _get_screener_store
from equicast_api._routers._v1._market._screener import _rows as module

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


BASE = "/api/v1/users/me/market"


class FakeStore:
    def scope_options(self) -> Any:
        from types import SimpleNamespace

        return SimpleNamespace(fields={"region": [("us", 1)]})

    def __init__(self) -> None:
        self.page = ScreenerPage((), 0)
        self.filters: list[ScreenFilter] = []
        self.lists: dict[str, Any] = {}
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self.error: Exception | None = None
        self.in_scope: set[str] | None = None

    def query(self, screen: ScreenFilter) -> ScreenerPage:
        self.filters.append(screen)
        if self.error:
            raise self.error
        return self.page

    def scope_symbols(self, scope: Any, ready_only: bool = False) -> set[str] | None:
        return self.in_scope

    def regions(self) -> set[str]:
        return {"us"}

    def exchanges(self, instrument_type: str, region: str | None) -> list[tuple[str, int]]:
        self.calls.append(("exchanges", (instrument_type, region)))
        return self.lists.get("exchanges", [])  # type: ignore[no-any-return]

    def sectors(self, instrument_type: str) -> list[tuple[str, int]]:
        self.calls.append(("sectors", (instrument_type,)))
        return self.lists.get("sectors", [])  # type: ignore[no-any-return]

    def industries(self, instrument_type: str, sector: str | None) -> list[tuple[str, int]]:
        self.calls.append(("industries", (instrument_type, sector)))
        return self.lists.get("industries", [])  # type: ignore[no-any-return]


@pytest.fixture
def store(client: TestClient) -> FakeStore:
    fake = FakeStore()
    client.app.dependency_overrides[_get_screener_store] = lambda: fake  # type: ignore[attr-defined]
    return fake


def row(**fields: Any) -> ScreenerRow:
    base: dict[str, Any] = {
        "symbol": "AAPL",
        "name": "Apple Inc.",
        "instrument_type": "EQUITY",
        "exchange": "NMS",
        "region": "us",
        "currency": "USD",
        "price": 200.0,
        "change_percent": 1.5,
        "market_cap_usd": 3e12,
        "pe_ratio": 30.0,
        "dividend_yield": 0.5,
    }
    base.update(fields)
    return ScreenerRow(**base)


def test_a_row_carries_every_figure_and_an_icon_link() -> None:
    response = module._row_response(
        row(cagr=12.4, website="https://www.apple.com", trend=(1.0, 2.0, 3.0)), None
    )
    assert response.model_dump() == {
        "symbol": "AAPL",
        "name": "Apple Inc.",
        "instrument_type": "EQUITY",
        "exchange": "NMS",
        "region": "us",
        "currency": "USD",
        "price": 200.0,
        "change_percent": 1.5,
        "market_cap_usd": 3e12,
        "pe_ratio": 30.0,
        "dividend_yield": 0.5,
        "icon_url": "/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com",
        "cagr": 12.4,
        "avg_volume": None,
        "volatility": None,
        "expiry": None,
        "in_scope": True,
        "trend": [1.0, 2.0, 3.0],
    }


def test_a_row_without_a_website_has_no_icon_link_and_no_trend() -> None:
    response = module._row_response(row(), None)
    assert response.icon_url is None
    assert response.trend == []
    assert response.cagr is None


def test_a_row_is_in_scope_when_its_symbol_is_in_the_set_or_there_is_none() -> None:
    assert module._row_response(row(), {"AAPL"}).in_scope is True
    assert module._row_response(row(), {"MSFT"}).in_scope is False
    assert module._row_response(row(), None).in_scope is True


def test_the_website_itself_is_not_exposed() -> None:
    assert (
        "website" not in module._row_response(row(website="https://x.example"), None).model_dump()
    )
