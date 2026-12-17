"""A signed-in user's broker and spreadsheet imports."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._config import _catalog as catalog

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

    from equicast._client._scope import _Scope
    from equicast._db._database import Database
    from equicast.imports._isin_lookup import _Search
    from equicast.imports._types import ImportPreview, ImportResult


_PAGE_LIMIT: int = catalog._section("import_paging", catalog._IMPORTS)["default_limit"]


class Imports:
    """Review, remap and commit imported positions and trades, and look back at past runs."""

    def __init__(self, database: Database, scope: _Scope) -> None:
        from equicast.imports._store import _ImportStore

        self._store = _ImportStore(database)
        self._scope = scope

    def preview(
        self,
        account_id: int,
        source: str,
        content: bytes,
        search: _Search | None = None,
        rate: Callable[[str, str], float | None] | None = None,
        rate_on: Callable[[str, str, str], float | None] | None = None,
        progress: Callable[[str, int, int], None] | None = None,
    ) -> ImportPreview:
        """Read a broker or spreadsheet file and work out what importing it would do."""
        return self._store.preview(
            self._scope.id, account_id, source, content, search, rate, rate_on, progress
        )

    def remap(
        self,
        import_id: str,
        mappings: Mapping[str, str],
        destinations: Mapping[str, int] | None = None,
    ) -> ImportPreview:
        """Change how imported symbols map to tickers and where they go."""
        return self._store.remap(self._scope.id, import_id, mappings, destinations)

    def commit(
        self,
        import_id: str,
        tickers: Iterable[str] | None = None,
        describe: Callable[[str], tuple[str, str, str, str] | None] | None = None,
        mappings: Mapping[str, str] | None = None,
        destinations: Mapping[str, int] | None = None,
        progress: Callable[[str, int, int], None] | None = None,
    ) -> ImportResult:
        """Write a reviewed import to the user's accounts.

        ``progress(stage, done, total)`` is told how far the ``saving`` stage is.
        """
        return self._store.commit(
            self._scope.id, import_id, tickers, describe, mappings, destinations, progress
        )

    def runs(
        self,
        sort: str = "created_at",
        descending: bool = True,
        limit: int = _PAGE_LIMIT,
        offset: int = 0,
    ) -> tuple[list[dict[str, object]], int]:
        """Return a page of past import runs and the total number of runs."""
        return self._store.runs(self._scope.id, sort, descending, limit, offset)

    def run_holdings(self, run_id: int) -> list[dict[str, object]]:
        """Return the holdings an import run wrote."""
        return self._store.run_holdings(self._scope.id, run_id)

    def run_trades(self, run_id: int) -> list[dict[str, object]]:
        """Return the trades an import run wrote."""
        return self._store.run_trades(self._scope.id, run_id)
