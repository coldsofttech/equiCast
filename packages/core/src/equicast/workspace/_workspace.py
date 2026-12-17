"""Lay out one user's cached data under a root folder."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self

from equicast._config import _catalog as catalog

if TYPE_CHECKING:
    from pathlib import Path

    from equicast.market import MarketSearch
    from equicast.market.providers import Provider
    from equicast.screener import ScreenerStore

_LAYOUT = catalog._section("workspace", catalog._PATHS)
_CACHE_DIR: str = _LAYOUT["cache_dir"]
_SHARED_DIR: str = _LAYOUT["shared_dir"]
_SCREENER_DIR: str = _LAYOUT["screener_dir"]
_SCREENER_DB: str = _LAYOUT["screener_db"]
_MARKET_DIR: str = _LAYOUT["market_dir"]


class Workspace:
    """The cached data of one user, kept under a root folder.

    The folder names are decided here, so a caller only says where the root is. Everything in it
    can be downloaded again.
    """

    def __init__(self, root: Path) -> None:
        import threading

        self._root = root
        self._lock = threading.Lock()
        self._store: ScreenerStore | None = None
        self._searches: dict[Provider, MarketSearch] = {}

    @classmethod
    def for_user(cls, guid: str) -> Self:
        """Return the workspace of the user with this GUID, in the app's data folder.

        Raises:
            ValidationError: If the GUID is empty or is not a single folder name.
        """
        return cls(_cache_root() / _folder_name(guid))

    @classmethod
    def shared(cls) -> Self:
        """Return the workspace for what belongs to no user, such as company icons."""
        return cls(_cache_root() / _SHARED_DIR)

    def delete(self) -> None:
        """Delete everything in the workspace; a folder that is already gone is not an error.

        The workspace can be used again afterwards and starts empty.

        Raises:
            OSError: If the folder cannot be removed, for example because a file is in use.
        """
        import contextlib
        import shutil

        with self._lock:
            self._store = None
            self._searches.clear()
            with contextlib.suppress(FileNotFoundError):
                shutil.rmtree(self._root)

    def screener_store(self) -> ScreenerStore:
        """Return the Screener's store, the same one every time."""
        with self._lock:
            return self._open_store()

    def market_search(self, provider: Provider) -> MarketSearch:
        """Return a search over the named vendor that falls back on the Screener's store.

        The same search is returned for the same vendor every time.

        Raises:
            ImportError: If the vendor's extra is not installed.
        """
        from equicast.market import MarketSearch

        with self._lock:
            search = self._searches.get(provider)
            if search is None:
                from equicast.market._cache._store import _remove_legacy_cache
                from equicast.market._db._paths import _market_db_path

                _remove_legacy_cache(self._root / _MARKET_DIR)
                search = MarketSearch.for_provider(
                    provider, _market_db_path().parent, self._open_store()
                )
                self._searches[provider] = search
            return search

    def _open_store(self) -> ScreenerStore:
        if self._store is None:
            from equicast.screener import ScreenerStore

            self._store = ScreenerStore(self._root / _SCREENER_DIR / _SCREENER_DB)
        return self._store


def _cache_root() -> Path:
    from equicast._db import default_db_path

    return default_db_path().parent / _CACHE_DIR


def _folder_name(guid: str) -> str:
    from pathlib import PurePath

    from equicast.errors import ValidationError

    if not guid or guid in {".", ".."} or PurePath(guid).name != guid or "\\" in guid:
        raise ValidationError("A user's folder must be named by one plain GUID.")
    return guid
