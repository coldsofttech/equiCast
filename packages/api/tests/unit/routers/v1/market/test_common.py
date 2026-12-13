"""The shared market dependencies: errors, links and the per-user stores."""

from typing import TYPE_CHECKING

import pytest
from equicast.screener import ScreenerStore, ScreenerSync

from equicast_api._routers._v1._market import _common as common
from equicast_api._routers._v1._market._common import (
    ICON_ERRORS,
    SEARCH_ERRORS,
    _get_screener_store,
    _get_screener_sync,
    get_live_quotes,
    icon_url,
)

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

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


def test_the_documented_error_statuses() -> None:
    assert set(ICON_ERRORS) == {404, 422, 502}
    assert set(SEARCH_ERRORS) == {422, 502}
    assert all("description" in entry for entry in (*ICON_ERRORS.values(), *SEARCH_ERRORS.values()))


@pytest.mark.parametrize(
    ("website", "expected"),
    [
        (
            "https://www.apple.com",
            "/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com",
        ),
        ("apple.com", "/api/v1/market/icon?website=apple.com"),
        (
            "https://www.apple.com/a path?x=1&y=2",
            "/api/v1/market/icon?website=https%3A%2F%2Fwww.apple.com%2Fa%20path%3Fx%3D1%26y%3D2",
        ),
    ],
)
def test_a_valid_website_gives_a_link_with_the_address_encoded(website: str, expected: str) -> None:
    assert icon_url(website) == expected


@pytest.mark.parametrize(
    "website", ["", "   ", "localhost", "https://127.0.0.1", "not a site", "https://exa mple.com"]
)
def test_an_unusable_website_gives_no_link(website: str) -> None:
    assert icon_url(website) is None


def test_the_screener_store_lives_next_to_the_apps_database(tmp_path: Path) -> None:
    store = _get_screener_store(GUID)
    assert isinstance(store, ScreenerStore)
    expected = (
        tmp_path / "ColdSoft Technologies" / "equiCast" / "cache" / GUID / "screener" / "cache.db"
    )
    assert store._path == expected


def test_the_screener_store_is_built_once_per_user() -> None:
    assert _get_screener_store(GUID) is _get_screener_store(GUID)
    assert _get_screener_store(GUID) is not _get_screener_store(OTHER)


def test_the_screener_job_is_built_once_per_user_on_that_users_store() -> None:
    sync = _get_screener_sync(GUID)
    assert isinstance(sync, ScreenerSync)
    assert _get_screener_sync(GUID) is sync
    assert _get_screener_sync(OTHER) is not sync
    assert common.running_syncs() == [sync, _get_screener_sync(OTHER)]
