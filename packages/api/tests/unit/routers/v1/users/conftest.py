"""Fixtures for the user routes: a signed-in user and an ISIN store with its own community list."""

from types import SimpleNamespace
from typing import TYPE_CHECKING

import pytest
from equicast import IsinStore, TickerMapper
from equicast.community import CommunityIsinList

from equicast_api._routers._v1._users._isin import _get_isin_store

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from equicast import EquiCast
    from fastapi.testclient import TestClient

_SIGNED_IN = ("test_isin", "test_isin_set", "test_ticker_mappings")


@pytest.fixture(autouse=True)
def _signed_in(request: pytest.FixtureRequest, make_user: Callable[..., object]) -> None:
    """Sign a user in for the modules whose tests never register one themselves."""
    if request.module.__name__.rsplit(".", 1)[-1] in _SIGNED_IN:
        make_user()


@pytest.fixture
def stores(equicast: EquiCast, client: TestClient, tmp_path: Path) -> SimpleNamespace:
    """The ISIN store the routes use, with a community list kept in the test folder."""
    isin_list = CommunityIsinList(tmp_path / "isin.json", seed_path=tmp_path / "none.json")
    isins = IsinStore(equicast.path, isin_list)
    client.app.dependency_overrides[_get_isin_store] = lambda: isins  # type: ignore[attr-defined]
    return SimpleNamespace(isins=isins, isin_list=isin_list, mapper=TickerMapper(equicast.path))
