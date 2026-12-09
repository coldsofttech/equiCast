"""The work of a refresh: prices, then lookups."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast.screener._sync._facade._state import _State

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast.market import Snapshot


class _Steps(_State):
    """The work of a refresh: prices, then lookups."""

    def _refresh(self, force: bool) -> bool:
        from contextlib import closing

        from equicast.screener._sync._fetching import _fetch_each
        from equicast.screener._sync._settings import (
            _DAY,
            _HOUR,
            BATCH_SIZE,
            FUNDAMENTALS_FRESH_DAYS,
            PROFILE_FRESH_DAYS,
            RETRY_UNKNOWN_DAYS,
            ROW_FRESH_HOURS,
        )

        self._store._sync_listings(self._listings())
        now = self._clock()
        fresh_before = now + 1 if force else now - ROW_FRESH_HOURS * _HOUR
        retry_before = now + 1 if force else now - RETRY_UNKNOWN_DAYS * _DAY
        fundamentals_before = now + 1 if force else now - FUNDAMENTALS_FRESH_DAYS * _DAY
        identity_before = now + 1 if force else now - PROFILE_FRESH_DAYS * _DAY
        due = self._store._due(fresh_before, retry_before)
        with self._lock:
            self._total = len(due)
        rates = self._rates(self._store._currencies())
        batches = [due[start : start + BATCH_SIZE] for start in range(0, len(due), BATCH_SIZE)]
        with closing(_fetch_each(self._load_snapshots, batches, self._schedule.threads)) as results:
            for batch, snapshots in results:
                if self._halted():
                    return False
                self._store._apply(
                    batch, snapshots, rates, self._clock(), fundamentals_before, identity_before
                )
                with self._lock:
                    self._done += len(batch)
        if self._halted():
            return False
        missing = self._store._unconverted_currencies() - rates.keys()
        if missing:
            rates.update(self._rates(missing))
        self._store._convert_missing(rates)
        self._store._mark_primary(rates)
        self._schedule.mark_completed()
        return self._look_up(force)

    def _look_up(self, force: bool) -> bool:
        """Run the second step: each security in scope gets its website, growth and chart."""
        from equicast.screener._sync._profiles import _look_up_details

        return _look_up_details(
            store=self._store,
            website=self._website,
            history=self._history,
            fund_facts=self._fund_facts,
            growth=self._growth,
            clock=self._clock,
            stop=_Halt(self),
            pause=self._pause,
            workers=self._schedule.threads,
            begin=self._begin_profiles,
            scope=self._scope() if self._scope else None,
            advance=self._advance,
            force=force,
        )

    def _begin_profiles(self, total: int, done: int) -> None:
        with self._lock:
            self._phase = "profiles"
            self._total = total
            self._done = done
            self._lookups_began = (self._clock(), done)

    def _advance(self) -> None:
        with self._lock:
            self._done += 1

    def _load_snapshots(self, symbols: list[str]) -> list[Snapshot]:
        return self._pause.retrying(lambda: self._snapshots(symbols))

    def _rates(self, currencies: Iterable[str]) -> dict[str, float]:
        """Return the US dollars one unit of each currency is worth, as far as the vendor knows."""
        from equicast.screener._currencies import _DOLLAR, _major_unit, _rate_symbol
        from equicast.screener._sync._settings import BATCH_SIZE

        wanted = {currency for currency in currencies if currency}
        rates = {currency: 1.0 for currency in wanted if _major_unit(currency) == _DOLLAR}
        rates[_DOLLAR] = 1.0
        symbols = sorted({_rate_symbol(currency) for currency in wanted} - {_rate_symbol(_DOLLAR)})
        quoted: dict[str, float] = {}
        for start in range(0, len(symbols), BATCH_SIZE):
            for snapshot in self._load_snapshots(symbols[start : start + BATCH_SIZE]):
                if snapshot.price:
                    quoted[snapshot.symbol.upper()] = snapshot.price
        for currency in wanted:
            rate = quoted.get(_rate_symbol(currency).upper())
            if rate is not None:
                rates[currency] = rate
        return rates


class _Halt:
    """Tells the lookup step to end when the refresh was stopped or its file was deleted."""

    def __init__(self, sync: _State) -> None:
        self._sync = sync

    def is_set(self) -> bool:
        return self._sync._halted()
