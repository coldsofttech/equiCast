"""Importing positions from a file.

The readers live in ``equicast.integrations`` and are pure: they take a file-like object and return
a ``ParseResult``, or raise ``ImportParseError`` when the file itself is the wrong shape. A row that
cannot be used is collected as an ``InvalidRow`` and never stops the rest of the file.
``plan_average_positions`` and ``plan_trades`` turn parsed rows into the positions an import would
write, given what an account already holds, without touching storage.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._config import _catalog as catalog
from equicast.imports._details import _details_of
from equicast.imports._preview import _PreviewPart

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

    from equicast.imports._types import ImportPreview, ImportResult, TradePlan


_PAGE_LIMIT: int = catalog._section("import_paging", catalog._IMPORTS)["default_limit"]


class _ImportStore(_PreviewPart):
    """Preview a file, then write the positions the user chose into an account."""

    def remap(
        self,
        user_id: int,
        import_id: str,
        mappings: Mapping[str, str],
        destinations: Mapping[str, int] | None = None,
    ) -> ImportPreview:
        """Work out a previewed import again with the symbols the user chose, saving nothing.

        ``mappings`` is every symbol chosen so far, by the ticker as the file gives it; they apply
        over the suggestions the preview made, and the import keeps its id and its expiry.
        ``destinations`` sends a symbol into one of the account's pies, by pie id; a symbol left
        out goes into the account.

        Raises:
            UnknownImportError: If the preview does not exist, has expired or is another user's.
            ValidationError: If a ticker is not in the file, a symbol is invalid or a pie is not
                the account's.
        """
        pending = self._live(user_id, import_id)
        return self._preview_of(
            import_id,
            pending,
            self._override(pending.instruments, mappings),
            self._destinations(pending.account_id, destinations),
        )

    def commit(
        self,
        user_id: int,
        import_id: str,
        tickers: Iterable[str] | None = None,
        describe: Callable[[str], tuple[str, str, str, str] | None] | None = None,
        mappings: Mapping[str, str] | None = None,
        destinations: Mapping[str, int] | None = None,
        progress: Callable[[str, int, int], None] | None = None,
    ) -> ImportResult:
        """Write a previewed import, all of it or only the chosen tickers, and return what was set.

        ``tickers`` are symbols, as the preview lists them after mapping. ``mappings`` points a
        broker's ticker at another symbol, ahead of the suggestion. An instrument with no symbol is
        left out and reported as ``unresolved``. The symbol of each imported instrument is
        remembered, if it was a suggestion or was chosen by hand, so the next import resolves it
        without asking.

        ``describe`` returns a ticker's ``(name, exchange, instrument_type, website)``; it is asked
        only for tickers the account does not hold yet, and a ticker it fails on or does not know is
        saved with its ticker alone.

        ``destinations`` sends a symbol into one of the account's pies, by pie id, instead of the
        account; a symbol new to the pie starts at a 0% target and is never also added to the
        account.

        ``progress(stage, done, total)`` is told how far the ``saving`` stage is: one step for each
        new ticker looked up, which is the slow part of a commit.

        The positions are worked out again from what the account holds now, so a holding changed
        since the preview is extended from its current quantity.

        Raises:
            UnknownImportError: If the preview does not exist, has expired or is another user's.
            ValidationError: If a chosen ticker is not in the file, a symbol is invalid or a pie is
                not the account's.
            DuplicateImportError: If the file was already imported into the account.
        """
        from equicast.errors._base import ValidationError
        from equicast.imports._isin_lookup import _described
        from equicast.imports._trades_plan import _mapping_source, _positions, _with_symbols
        from equicast.imports._types import _POSITIONS_REFUSED, ImportResult
        from equicast.integrations import PROVIDERS

        pending = self._live(user_id, import_id)
        if PROVIDERS[pending.source].kind == "positions" and self._per_transaction(user_id):
            raise ValidationError(_POSITIONS_REFUSED)
        instruments = self._override(pending.instruments, mappings or {})
        rows = _with_symbols(pending.rows, instruments)
        if tickers is not None:
            chosen = {ticker.strip().upper() for ticker in tickers}
            unknown = chosen - {row.ticker.upper() for row in rows}
            if unknown:
                raise ValidationError(f"not in the file: {', '.join(sorted(unknown))}")
            rows = [row for row in rows if row.ticker.upper() in chosen]
            instruments = [i for i in instruments if i.symbol and i.symbol.upper() in chosen]

        describe = _described(instruments, describe)
        where = self._destinations(pending.account_id, destinations)
        plans: dict[int, TradePlan] = {}
        if PROVIDERS[pending.source].kind == "trades":
            plans = self._trade_plans(user_id, pending.account_id, rows, where)
            planned = _positions(plans)
        else:
            planned = self._position_plans(pending.account_id, rows, where, pending.rates)
        trade_plan = plans.pop(0, None)
        in_account = [p for p in planned if not p.pie_id]
        details = _details_of(in_account, describe, progress)
        self._imports.apply(
            user_id,
            pending.account_id,
            pending.source,
            pending.file_hash,
            pending.row_count,
            [(p.ticker.upper(), p.quantity, p.average_price) for p in in_account],
            details,
            trade_plan,
            [i.source_ticker for i in instruments if i.symbol],
            _mapping_source(pending.source),
            self._mapper.rows(self._to_remember(pending.source, instruments)),
            {p.ticker.upper(): p.currency for p in in_account if p.currency},
            [(p.pie_id, p.ticker, p.quantity, p.average_price) for p in planned if p.pie_id],
            plans,
            {p.ticker.upper(): p.fx_rate for p in in_account},
        )
        del self._pending[import_id]
        unresolved = [i.source_ticker for i in instruments if not i.symbol]
        matched = [i for i in instruments if i.symbol and i.isin]
        if PROVIDERS[pending.source].kind != "trades":
            return ImportResult(
                planned, unresolved=unresolved, account_id=pending.account_id, matched=matched
            )
        every = ([trade_plan] if trade_plan else []) + list(plans.values())
        return ImportResult(
            planned,
            sum(len(plan.trades) for plan in every),
            sum(len(plan.duplicates) for plan in every),
            sorted((r for plan in every for r in plan.rejected), key=lambda r: r.row_number),
            unresolved,
            pending.account_id,
            matched,
        )

    def runs(
        self,
        user_id: int,
        sort: str = "created_at",
        descending: bool = True,
        limit: int = _PAGE_LIMIT,
        offset: int = 0,
    ) -> tuple[list[dict[str, object]], int]:
        """Return a page of the user's confirmed imports and how many there are in all."""
        return self._imports.runs(user_id, sort, descending, limit, offset)

    def run_holdings(self, user_id: int, run_id: int) -> list[dict[str, object]]:
        """Return the holdings an import left.

        Raises:
            UnknownImportError: If the user has no such import.
        """
        from equicast.errors import UnknownImportError

        found = self._imports.run_holdings(user_id, run_id)
        if found is None:
            raise UnknownImportError("no such import")
        return found

    def run_trades(self, user_id: int, run_id: int) -> list[dict[str, object]]:
        """Return the trades an import added.

        Raises:
            UnknownImportError: If the user has no such import.
        """
        from equicast.errors import UnknownImportError

        found = self._imports.run_trades(user_id, run_id)
        if found is None:
            raise UnknownImportError("no such import")
        return found
