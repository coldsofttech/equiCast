"""The market provider, the live refresher and the user's scope."""

from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import pytest
from equicast import MarketSearch
from equicast.market import Provider
from equicast.screener import ScreenerStore
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from equicast_api._live import LiveQuotes
from equicast_api._routers._v1._market import _common as common
from equicast_api._routers._v1._market._common import (
    Market,
    _get_market_search,
    _get_shared_market,
    _get_user_guid,
    get_live_quotes,
)

if TYPE_CHECKING:
    from collections.abc import Iterator

GUID = "11111111-1111-1111-1111-111111111111"


OTHER = "22222222-2222-2222-2222-222222222222"


@pytest.fixture(autouse=True)
def _fresh_caches() -> Iterator[None]:
    caches = (common._workspace, common._shared_workspace, get_live_quotes)

    def clear() -> None:
        for cache in caches:
            cache.cache_clear()
        common._SYNCS.clear()

    clear()
    yield
    clear()


def test_a_market_search_is_built_per_user_and_provider_and_kept() -> None:
    first = common._market_search(GUID, Provider.YAHOO_FINANCE)
    assert isinstance(first, MarketSearch)
    assert common._market_search(GUID, Provider.YAHOO_FINANCE) is first
    assert common._market_search(OTHER, Provider.YAHOO_FINANCE) is not first


def test_the_cache_lives_next_to_the_apps_database(tmp_path: Path) -> None:
    search = common._market_search(GUID, Provider.YAHOO_FINANCE)
    cached = cast("Any", search._provider)
    assert cached._cache._directory == str(
        tmp_path / "ColdSoft Technologies" / "equiCast" / "cache" / GUID / "market"
    )


def test_what_belongs_to_no_user_is_cached_in_a_shared_folder(tmp_path: Path) -> None:
    cached = cast("Any", _get_shared_market()._provider)
    assert cached._cache._directory == str(
        tmp_path / "ColdSoft Technologies" / "equiCast" / "cache" / "shared" / "market"
    )


def test_the_dependency_defaults_to_yahoo_finance() -> None:
    assert _get_market_search(GUID) is common._market_search(GUID, Provider.YAHOO_FINANCE)


def test_the_dependency_reads_the_provider_header() -> None:
    app = FastAPI()
    app.dependency_overrides[_get_user_guid] = lambda: GUID

    @app.get("/who")
    def who(market: Market) -> dict[str, bool]:
        return {"same": market is common._market_search(GUID, Provider.YAHOO_FINANCE)}

    client = TestClient(app)
    assert client.get("/who").json() == {"same": True}
    assert client.get("/who", headers={"X-Market-Provider": "yahoo_finance"}).json() == {
        "same": True
    }
    assert client.get("/who", headers={"X-Market-Provider": "bloomberg"}).status_code == 422


def test_the_provider_header_is_documented() -> None:
    app = FastAPI()

    @app.get("/who")
    def who(market: Market) -> None: ...

    parameters = app.openapi()["paths"]["/who"]["get"]["parameters"]
    parameter = next(item for item in parameters if item["in"] == "header")
    assert parameter["name"] == "x-market-provider"
    assert parameter["in"] == "header"
    assert parameter["schema"]["default"] == "yahoo_finance"


def test_the_dependency_aliases_use_the_functions() -> None:
    def fake() -> str:
        return "fake"

    app = FastAPI()

    @app.get("/x")
    def route(market: Market) -> str:
        return str(market)

    app.dependency_overrides[_get_market_search] = fake
    assert TestClient(app).get("/x").json() == "fake"
    assert Depends is not None


def test_the_live_refresher_is_built_once(monkeypatch: pytest.MonkeyPatch) -> None:
    live = get_live_quotes()
    assert isinstance(live, LiveQuotes)
    assert get_live_quotes() is live


def test_the_live_refresher_asks_the_search_of_the_named_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[str] = []

    def quote(self: MarketSearch, symbol: str) -> str:
        seen.append(symbol)
        return "q"

    monkeypatch.setattr(MarketSearch, "quote", quote)
    live = get_live_quotes()
    fetched = cast("Any", live._fetch(common.live_key(GUID, Provider.YAHOO_FINANCE), "aapl"))
    assert fetched == "q"
    assert seen == ["aapl"]
    live.stop()


def test_the_live_refresher_refuses_an_unknown_provider() -> None:
    live = get_live_quotes()
    with pytest.raises(ValueError, match="is not a valid Provider"):
        live._fetch(f"{GUID}|bloomberg", "aapl")


def test_a_saved_scope_is_the_current_one() -> None:
    from equicast.screener import Scope

    saved = Scope(everything=True)

    assert common._current_scope(saved, ScreenerStore(Path("unused.db"))) is saved


def test_a_user_with_no_saved_scope_gets_the_default(tmp_path: Path) -> None:
    from equicast.screener import Scope

    scope = common._current_scope(None, ScreenerStore(tmp_path / "screener.db"))

    assert isinstance(scope, Scope)
    assert scope.everything is False
    assert [rule.field for rule in scope.rules] == ["region"]
    assert scope.limit is not None


def test_a_refresh_looks_up_the_scope_the_user_saved(tmp_path: Path) -> None:
    from equicast.screener import Scope

    from equicast_api._sessions import get_equicast

    equicast = get_equicast()
    equicast.register("alice", "correct horse")
    session = equicast.login("alice", "correct horse")
    session.profile.set_screener_scope(Scope(everything=True))
    guid = session.profile.guid()
    assert guid is not None

    sync = common.screener_sync_for(guid)

    assert sync._scope is not None
    assert sync._scope() == Scope(everything=True)
