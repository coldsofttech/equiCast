"""Reads a file and works out what it would do."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.imports._convert import _ConvertPart

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from equicast.imports._isin_lookup import _Search
    from equicast.imports._ticker_mapping import ImportInstrument
    from equicast.imports._types import ImportPreview, _Pending
    from equicast.integrations import AveragePriceRow, TradeRow


class _PreviewPart(_ConvertPart):
    """Reads a file and works out what it would do."""

    def preview(
        self,
        user_id: int,
        account_id: int,
        source: str,
        content: bytes,
        search: _Search | None = None,
        rate: Callable[[str, str], float | None] | None = None,
        rate_on: Callable[[str, str, str], float | None] | None = None,
        progress: Callable[[str, int, int], None] | None = None,
    ) -> ImportPreview:
        """Read a file and work out what it would write, without writing it.

        ``source`` may be ``"auto"``, which picks the reader from the header. ``search`` looks an
        ISIN up in the market, to suggest a symbol for a broker's ticker; a failed lookup leaves
        the instrument without one rather than failing the preview. ``rate`` returns the current
        rate from one currency to another; with it, the prices of an average-price file in
        another currency than the user's are converted, and a row whose rate cannot be found is
        left out as invalid. A row with no currency is taken as already in the user's. ``rate_on``
        returns the rate on a day (``YYYY-MM-DD``); with it, a trade in another currency than the
        user's, and without a rate of its own, is converted at the rate on its trade date.
        ``progress(stage, done, total)`` is told how far the ``rates`` and ``tickers`` lookups are.

        Raises:
            ValidationError: If the source is unknown, the file is too large, too long or
                unreadable (``ImportParseError``), or it is a file of positions and the user's
                transaction type is per transaction.
            UnknownAccountError: If the user has no account with this id.
            DuplicateImportError: If the file was already imported into the account.
        """
        import hashlib
        import io
        import time
        import uuid

        from equicast.errors import DuplicateImportError, UnknownAccountError
        from equicast.errors._base import ValidationError
        from equicast.holdings._store import _validate
        from equicast.imports._positions_plan import _detect_source
        from equicast.imports._types import (
            _POSITIONS_REFUSED,
            _PREVIEW_SECONDS,
            MAX_FILE_BYTES,
            MAX_ROWS,
            _Pending,
        )
        from equicast.integrations import PROVIDERS, InvalidRow, TradeRow

        if source == "auto":
            source = _detect_source(content)
        provider = PROVIDERS.get(source)
        if provider is None:
            raise ValidationError(f"unknown import source {source!r}")
        if len(content) > MAX_FILE_BYTES:
            raise ValidationError(f"the file must be at most {MAX_FILE_BYTES // 1024 // 1024} MB")
        if self._accounts.find(user_id, account_id) is None:
            raise UnknownAccountError("account not found")
        per_transaction = self._per_transaction(user_id)
        if per_transaction and provider.kind == "positions":
            raise ValidationError(_POSITIONS_REFUSED)
        file_hash = hashlib.sha256(content).hexdigest()
        done = self._imports.imported_tickers(account_id, source, file_hash)
        if done is not None and not done:  # imported before tickers were recorded
            raise DuplicateImportError("this file was already imported into this account")

        result = provider.parse(io.BytesIO(content))
        if len(result.rows) + len(result.invalid_rows) > MAX_ROWS:
            raise ValidationError(f"the file must have at most {MAX_ROWS} rows")
        rows: list[AveragePriceRow | TradeRow] = []
        invalid = list(result.invalid_rows)
        for row in result.rows:
            price = row.price if isinstance(row, TradeRow) else row.average_price
            try:
                _validate(row.ticker, (), row.no_of_shares, price)
            except ValidationError as error:
                invalid.append(InvalidRow(row.row_number, row.ticker, str(error)))
            else:
                rows.append(row)

        rates: dict[str, float] = {}
        if rate is not None:
            rows = self._convert(user_id, rows, invalid, rates, rate)
        if rate_on is not None:
            rows = self._convert_trades(user_id, rows, invalid, rate_on, progress)

        already: list[str] = []
        if done:
            in_file = {row.ticker.upper() for row in rows}
            if rows and in_file <= done:
                raise DuplicateImportError(
                    "every ticker in this file was already imported into this account"
                )
            already = sorted(in_file & done)
            rows = [row for row in rows if row.ticker.upper() not in done]

        instruments = self._resolve(user_id, source, rows, search, progress)
        now = time.monotonic()
        self._pending = {key: p for key, p in self._pending.items() if p.expires > now}
        import_id = uuid.uuid4().hex
        in_file = {row.ticker.upper() for row in rows}
        pending = _Pending(
            user_id,
            account_id,
            source,
            file_hash,
            len(rows),
            rows,
            instruments,
            invalid,
            result.skipped,
            [a for a in result.corporate_actions if a.ticker.upper() in in_file],
            already,
            now + _PREVIEW_SECONDS,
            rates,
        )
        self._pending[import_id] = pending
        return self._preview_of(import_id, pending, instruments, {})

    def _preview_of(
        self,
        import_id: str,
        pending: _Pending,
        instruments: list[ImportInstrument],
        destinations: Mapping[str, int],
    ) -> ImportPreview:
        from equicast.imports._trades_plan import _positions, _with_symbols
        from equicast.imports._types import ImportPreview
        from equicast.integrations import PROVIDERS

        mapped = _with_symbols(pending.rows, instruments)
        invalid = list(pending.invalid)
        pies = [(pie.id, pie.name) for pie in self._pies.for_account(pending.account_id)]
        if PROVIDERS[pending.source].kind == "trades":
            plans = self._trade_plans(pending.user_id, pending.account_id, mapped, destinations)
            trades = sorted(
                (t for plan in plans.values() for t in plan.trades),
                key=lambda row: (row.trade_date, row.row_number),
            )
            invalid += [r for plan in plans.values() for r in plan.rejected]
            invalid.sort(key=lambda row: row.row_number)
            return ImportPreview(
                import_id,
                pending.account_id,
                pending.source,
                _positions(plans),
                invalid,
                "trades",
                trades,
                [t for plan in plans.values() for t in plan.duplicates],
                instruments,
                pending.skipped,
                pending.corporate_actions,
                self._notes(pending.user_id, trades),
                pending.already_imported,
                pies,
            )
        invalid.sort(key=lambda row: row.row_number)
        return ImportPreview(
            import_id,
            pending.account_id,
            pending.source,
            self._position_plans(pending.account_id, mapped, destinations, pending.rates),
            invalid,
            instruments=instruments,
            skipped=pending.skipped,
            corporate_actions=pending.corporate_actions,
            already_imported=pending.already_imported,
            pies=pies,
        )
