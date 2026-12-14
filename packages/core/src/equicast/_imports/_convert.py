"""Currency conversion and planning per destination."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from equicast._imports._resolve import _ResolvePart

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from equicast._imports._types import PlannedPosition, TradePlan
    from equicast.integrations import AveragePriceRow, InvalidRow, TradeRow


class _ConvertPart(_ResolvePart):
    """Currency conversion and planning per destination."""

    def _convert(
        self,
        user_id: int,
        rows: list[AveragePriceRow | TradeRow],
        invalid: list[InvalidRow],
        rates: dict[str, float],
        rate: Callable[[str, str], float | None],
    ) -> list[AveragePriceRow | TradeRow]:
        """Find the rate of each currency in an average-price file; drop rows it is missing for."""
        from equicast._imports._positions_plan import split_currency
        from equicast.integrations import AveragePriceRow, InvalidRow

        user = self._users.find_by_id(user_id)
        default = (user.currency if user else "GBP").upper()
        missing: set[str] = set()
        for row in rows:
            code = row.currency if isinstance(row, AveragePriceRow) else None
            if not code or code in rates or code in missing:
                continue
            major = split_currency(code)[0]
            found = 1.0 if major == default else rate(major, default)
            if found:
                rates[code] = found
            else:
                missing.add(code)
        kept: list[AveragePriceRow | TradeRow] = []
        for row in rows:
            if isinstance(row, AveragePriceRow) and row.currency in missing:
                major = split_currency(row.currency)[0]
                reason = f"No exchange rate from {major} to {default}"
                invalid.append(InvalidRow(row.row_number, row.ticker, reason))
            else:
                kept.append(row)
        return kept

    def _convert_trades(
        self,
        user_id: int,
        rows: list[AveragePriceRow | TradeRow],
        invalid: list[InvalidRow],
        rate_on: Callable[[str, str, str], float | None],
        progress: Callable[[str, int, int], None] | None = None,
    ) -> list[AveragePriceRow | TradeRow]:
        """Give each foreign trade without a rate the rate on its trade date; drop those missing."""
        from equicast._imports._positions_plan import split_currency
        from equicast.integrations import InvalidRow, TradeRow

        user = self._users.find_by_id(user_id)
        default = (user.currency if user else "GBP").upper()
        found: dict[tuple[str, str], float | None] = {}
        kept: list[AveragePriceRow | TradeRow] = []
        total = len(
            {
                (split_currency(row.currency)[0], row.trade_date)
                for row in rows
                if isinstance(row, TradeRow) and row.currency and not row.fx_rate
                if split_currency(row.currency)[0] != default
            }
        )
        for row in rows:
            if not isinstance(row, TradeRow) or not row.currency or row.fx_rate:
                kept.append(row)
                continue
            major = split_currency(row.currency)[0]
            if major == default:
                kept.append(row)
                continue
            key = (major, row.trade_date)
            if key not in found:
                if progress is not None:
                    progress("rates", len(found), total)
                found[key] = rate_on(major, default, row.trade_date)
            if found[key]:
                kept.append(replace(row, fx_rate=found[key], fx_rate_date=row.trade_date))
            else:
                reason = f"No exchange rate from {major} to {default} on {row.trade_date}"
                invalid.append(InvalidRow(row.row_number, row.ticker, reason))
        return kept

    def _trade_plans(
        self,
        user_id: int,
        account_id: int,
        rows: Sequence[AveragePriceRow | TradeRow],
        destinations: Mapping[str, int],
    ) -> dict[int, TradePlan]:
        """Plan the trades of each destination (``0`` is the account) on its own holdings."""
        from equicast._imports._trades_plan import _by_destination, _plan_trades
        from equicast.integrations import TradeRow

        derive = self._per_transaction(user_id)
        trades = [row for row in rows if isinstance(row, TradeRow)]
        return {
            pie_id: _plan_trades(
                group,
                self._held(account_id, pie_id),
                self._imports.ledger(account_id, pie_id),
                self._imports.known_trades(account_id, pie_id),
                derive=derive,
            )
            for pie_id, group in _by_destination(trades, destinations).items()
        }

    def _position_plans(
        self,
        account_id: int,
        rows: Sequence[AveragePriceRow | TradeRow],
        destinations: Mapping[str, int],
        rates: Mapping[str, float] | None = None,
    ) -> list[PlannedPosition]:
        from equicast._imports._positions_plan import _plan_average_positions
        from equicast._imports._trades_plan import _by_destination
        from equicast.integrations import AveragePriceRow

        positions = [row for row in rows if isinstance(row, AveragePriceRow)]
        return [
            replace(position, pie_id=pie_id)
            for pie_id, group in _by_destination(positions, destinations).items()
            for position in _plan_average_positions(group, self._held(account_id, pie_id), rates)
        ]
