from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from equicast import Workspace
from equicast.errors import ValidationError
from equicast.market import MarketSearch
from equicast.market.providers import Provider
from equicast.screener import ScreenerStore

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(autouse=True)
def _own_market_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep a search away from the market database shared by every user."""
    monkeypatch.setattr(
        "equicast.market._db._paths._market_db_path", lambda: tmp_path / "shared" / "market.db"
    )


def test_the_store_is_created_once(tmp_path: Path) -> None:
    workspace = Workspace(tmp_path)

    assert isinstance(workspace.screener_store(), ScreenerStore)
    assert workspace.screener_store() is workspace.screener_store()


def test_the_store_is_kept_in_the_screener_folder(tmp_path: Path) -> None:
    store = Workspace(tmp_path).screener_store()

    assert store._path == tmp_path / "screener" / "cache.db"


def test_a_search_is_created_once_per_vendor(tmp_path: Path) -> None:
    workspace = Workspace(tmp_path)

    search = workspace.market_search(Provider.YAHOO_FINANCE)

    assert isinstance(search, MarketSearch)
    assert workspace.market_search(Provider.YAHOO_FINANCE) is search


def test_a_search_falls_back_on_the_workspace_store(tmp_path: Path) -> None:
    workspace = Workspace(tmp_path)

    search = workspace.market_search(Provider.YAHOO_FINANCE)

    assert search._local is workspace.screener_store()


def test_two_workspaces_do_not_share_a_store(tmp_path: Path) -> None:
    first, second = Workspace(tmp_path / "a"), Workspace(tmp_path / "b")

    assert first.screener_store() is not second.screener_store()


def test_it_is_exported_from_the_package() -> None:
    from equicast.workspace import Workspace as Exported

    assert Exported is Workspace


@pytest.mark.parametrize("name", ["screener_store", "market_search"])
def test_its_methods_are_public(name: str) -> None:
    assert callable(getattr(Workspace, name))


def test_a_user_workspace_is_named_by_the_guid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    guid = "11111111-1111-1111-1111-111111111111"

    store = Workspace.for_user(guid).screener_store()

    assert store._path.parent.parent.name == guid
    assert store._path.parent.parent.parent.name == "cache"
    assert store._path.parent.parent.parent.parent.parent.parent == tmp_path


def test_the_shared_workspace_sits_beside_the_users(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    shared = Workspace.shared().screener_store()._path.parent.parent
    user = Workspace.for_user("abc").screener_store()._path.parent.parent

    assert shared.name == "shared"
    assert shared.parent == user.parent


@pytest.mark.parametrize("guid", ["", ".", "..", "../x", "a/b", "a\\b"])
def test_a_guid_that_is_not_one_folder_name_is_refused(guid: str) -> None:
    with pytest.raises(ValidationError):
        Workspace.for_user(guid)


def test_delete_removes_the_folder_and_starts_again(tmp_path: Path) -> None:
    root = tmp_path / "user"
    (root / "market").mkdir(parents=True)
    (root / "market" / "x.db").write_text("x")
    workspace = Workspace(root)
    before = workspace.screener_store()

    workspace.delete()

    assert not root.exists()
    assert workspace.screener_store() is not before


def test_delete_ignores_a_missing_folder(tmp_path: Path) -> None:
    Workspace(tmp_path / "never-made").delete()
