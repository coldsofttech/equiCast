"""Symbols, destinations and notes of an import."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence
    from pathlib import Path

    from equicast._db._database import Database
    from equicast.imports._isin_lookup import _Search
    from equicast.imports._ticker_mapping import ImportInstrument
    from equicast.imports._types import _Pending
    from equicast.integrations import AveragePriceRow, TradeRow


class _ResolvePart:
    """Symbols, destinations and notes of an import."""

    def __init__(self, path: Path | Database | None = None) -> None:
        from equicast._db import (
            AccountRepository,
            Database,
            HoldingRepository,
            ImportRepository,
            PieRepository,
            UserRepository,
        )
        from equicast.imports._ticker_mapping import TickerMapper

        database = Database.of(path)
        self._accounts = AccountRepository(database)
        self._holdings = HoldingRepository(database)
        self._imports = ImportRepository(database)
        self._pies = PieRepository(database)
        self._users = UserRepository(database)
        self._mapper = TickerMapper(path)
        self._pending: dict[str, _Pending] = {}

    def _destinations(
        self, account_id: int, destinations: Mapping[str, int] | None
    ) -> dict[str, int]:
        """Return the pie of each upper-case symbol, checking each is one of the account's."""
        from equicast.errors._base import ValidationError

        wanted = {symbol.strip().upper(): pie_id for symbol, pie_id in (destinations or {}).items()}
        pies = {pie.id for pie in self._pies.for_account(account_id)}
        unknown = {pie_id for pie_id in wanted.values() if pie_id and pie_id not in pies}
        if unknown:
            raise ValidationError(f"not a pie of this account: {sorted(unknown)[0]}")
        return {symbol: pie_id for symbol, pie_id in wanted.items() if pie_id}

    def _live(self, user_id: int, import_id: str) -> _Pending:
        import time

        from equicast.errors import UnknownImportError

        pending = self._pending.get(import_id)
        if pending is not None and pending.expires <= time.monotonic():
            del self._pending[import_id]
            pending = None
        if pending is None or pending.user_id != user_id:
            raise UnknownImportError("import not found or expired")
        return pending

    def _resolve(
        self,
        user_id: int,
        source: str,
        rows: Sequence[AveragePriceRow | TradeRow],
        search: _Search | None,
        progress: Callable[[str, int, int], None] | None = None,
    ) -> list[ImportInstrument]:
        from equicast.imports._trades_plan import _isin, _key, _mapping_source

        found = self._mapper.resolve(
            user_id,
            _mapping_source(source),
            [(row.ticker, _isin(row), row.currency) for row in rows],
            search,
            suggest=source == "trading212",
            progress=progress,
        )
        counts: dict[tuple[str, str], int] = {}
        for row in rows:
            key = _key(row.ticker, _isin(row))
            counts[key] = counts.get(key, 0) + 1
        return [replace(i, rows=counts.get(_key(i.source_ticker, i.isin), 0)) for i in found]

    def _override(
        self, instruments: list[ImportInstrument], mappings: Mapping[str, str]
    ) -> list[ImportInstrument]:
        """Apply symbols the user chose, by broker ticker, over the suggestions."""
        from equicast.errors._base import ValidationError
        from equicast.holdings._store import _validate
        from equicast.imports._types import _MANUAL

        wanted = {ticker.strip().upper(): symbol for ticker, symbol in mappings.items()}
        unknown = wanted.keys() - {i.source_ticker.upper() for i in instruments}
        if unknown:
            raise ValidationError(f"not in the file: {', '.join(sorted(unknown))}")
        result: list[ImportInstrument] = []
        for instrument in instruments:
            symbol = wanted.get(instrument.source_ticker.upper())
            if symbol is None:
                result.append(instrument)
                continue
            symbol = _validate(symbol, (), 0, 0)
            if symbol == (instrument.symbol or "").upper():
                result.append(instrument)
            else:
                result.append(
                    replace(
                        instrument,
                        symbol=symbol,
                        match=_MANUAL,
                        name="",
                        instrument_type="",
                        exchange="",
                    )
                )
        return result

    @staticmethod
    def _to_remember(
        source: str, instruments: Iterable[ImportInstrument]
    ) -> list[ImportInstrument]:
        """Pick the symbols that were suggested or typed; a saved one is already remembered.

        A generic file's tickers are symbols already, so only one the user changed is kept.
        """
        from equicast.imports._ticker_mapping import _NONE, _SAVED
        from equicast.imports._types import _MANUAL

        return [
            i
            for i in instruments
            if i.symbol
            and i.match not in (_SAVED, _NONE)
            and (source == "trading212" or i.match == _MANUAL)
        ]

    def _notes(self, user_id: int, trades: Iterable[TradeRow]) -> list[str]:
        """Say what a trades file will do that the user might not expect."""
        from equicast.imports._positions_plan import split_currency
        from equicast.imports._types import _AVERAGE_COST_NOTE

        notes = [] if self._per_transaction(user_id) else [_AVERAGE_COST_NOTE]
        user = self._users.find_by_id(user_id)
        default = (user.currency if user else "GBP").upper()
        foreign = sorted(
            {
                t.currency
                for t in trades
                if t.currency and t.fx_rate is None and split_currency(t.currency)[0] != default
            }
        )
        if foreign:
            notes.append(
                f"No exchange rate for {', '.join(foreign)} trades, so their prices are kept as "
                f"they are, not converted to {default}."
            )
        return notes

    def _per_transaction(self, user_id: int) -> bool:
        user = self._users.find_by_id(user_id)
        return user is not None and user.transaction_type == "per_transaction"

    def _held(self, account_id: int, pie_id: int = 0) -> dict[str, tuple[float, float]]:
        if pie_id:
            return {
                holding.symbol.upper(): (holding.quantity, holding.average_price)
                for holding in self._pies.holdings(pie_id)
            }
        return {
            holding.ticker.upper(): (holding.quantity, holding.average_price)
            for holding in self._holdings.for_account(account_id)
        }
