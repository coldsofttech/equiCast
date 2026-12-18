"""What the sync has stored, read without ever waiting on the vendor."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.market._models import FundHoldings, Quote
    from equicast.market._store import _MarketStore


class _Readers:
    """Reads of the market database that put anything missing first in the sync's line."""

    _store: _MarketStore

    def request(self, symbols: list[str]) -> None:
        """Put symbols first in line; the sync defines it."""
        raise NotImplementedError

    def quotes(self, symbols: list[str]) -> dict[str, tuple[Quote, str]]:
        """Return the stored latest price of each symbol that has one, with when it was reported.

        The result is keyed by the symbol in upper case. The caller never waits on the vendor: a
        symbol with no stored price is put first in the sync's line, which fetches and stores it in
        the background, so a later call finds it.
        """
        from equicast.market._models import Quote

        wanted = list(dict.fromkeys(s.upper() for s in symbols))
        stored = self._store._prices(wanted)
        if missing := [s for s in wanted if s not in stored]:
            self.request(missing)
        return {
            s: (Quote(p.price, p.previous_close, p.currency), p.as_of) for s, p in stored.items()
        }

    def instruments(self, symbols: list[str]) -> dict[str, tuple[str, str]]:
        """Return each symbol's stored ``(quote_type, name)``, keyed by the symbol in upper case.

        The caller never waits on the vendor: a symbol with no stored instrument is put first in the
        sync's line, so a later call finds it.
        """
        wanted = list(dict.fromkeys(s.upper() for s in symbols))
        found = self._store._instruments(wanted)
        if missing := [s for s in wanted if s not in found]:
            self.request(missing)
        return found

    def icon_websites(self, symbols: list[str]) -> dict[str, str]:
        """Return the stored website of each symbol, by upper-case symbol, for its icon.

        The caller never waits on the vendor: a symbol with no stored instrument is put first in
        the sync's line, so a later call finds it. A symbol with no website is left out.
        """
        wanted = list(dict.fromkeys(s.upper() for s in symbols))
        found = self._store._icon_sites(wanted)
        known = self._store._instruments(wanted)
        if missing := [s for s in wanted if s not in known]:
            self.request(missing)
        return found

    def fund_categories(self, symbols: list[str]) -> dict[str, str]:
        """Return the stored category of each symbol, keyed by the symbol in upper case.

        Only symbols whose fund facts were fetched are in the result; a symbol that is not a fund
        has an empty category. The others are put first in the sync's line.
        """
        wanted = list(dict.fromkeys(s.upper() for s in symbols))
        found = self._store._fund_categories(wanted)
        if missing := [s for s in wanted if s not in found]:
            self.request(missing)
        return found

    def profiles(self, symbols: list[str]) -> dict[str, tuple[str, str]]:
        """Return each symbol's stored ``(sector, industry)``, keyed by the symbol in upper case.

        The caller never waits on the vendor: a symbol with no stored profile is put first in the
        sync's line, so a later call finds it.
        """
        wanted = list(dict.fromkeys(s.upper() for s in symbols))
        found = self._store._profiles(wanted)
        if missing := [s for s in wanted if s not in found]:
            self.request(missing)
        return found

    def market_caps(self, symbols: list[str]) -> dict[str, float | None]:
        """Return each symbol's stored market cap, or net assets for an ETF or fund.

        The result is keyed by the symbol in upper case; a figure the vendor does not give is
        ``None``. The caller never waits on the vendor: a symbol whose figure is not stored yet
        is put first in the sync's line and left out, so a later call finds it.
        """
        wanted = list(dict.fromkeys(s.upper() for s in symbols))
        found = self._store._market_caps(wanted)
        if missing := [s for s in wanted if s not in found]:
            self.request(missing)
        return found

    def fund_holdings(self, symbols: list[str]) -> dict[str, FundHoldings | None]:
        """Return what each of the funds holds, keyed by the symbol in upper case.

        A fund the vendor has no figures for is ``None``. The caller never waits on the vendor: a
        fund that is not stored yet is put first in the sync's line and left out.
        """
        wanted = list(dict.fromkeys(s.upper() for s in symbols))
        found = self._store._fund_holdings(wanted)
        if missing := [s for s in wanted if s not in found]:
            self.request(missing)
        return found

    def cagr(self, symbol: str) -> dict[int, float | None] | None:
        """Return the compound annual growth over each trailing window, from the stored bars.

        The windows are keyed by years, and one the history does not reach back to is ``None``.
        The caller never waits on the vendor: a symbol with no stored bars gives ``None`` and is put
        first in the sync's line, so a later call finds it.
        """
        from datetime import date

        from equicast.market._models import PriceBar
        from equicast.metrics import CAGR, CAGR_YEARS

        stored = self.closes([symbol]).get(symbol.upper())
        if stored is None:
            return None
        bars = [
            PriceBar(date.fromisoformat(day), close, close, close, close, 0.0)
            for day, close in zip(*stored, strict=True)
        ]
        return {years: CAGR(years).calculate(bars) for years in CAGR_YEARS}

    def closes(
        self, symbols: list[str], interval: str | None = None
    ) -> dict[str, tuple[list[str], list[float]]]:
        """Return each symbol's stored closes as ``(keys, closes)``, oldest first.

        With no ``interval`` the keys are ISO dates of daily bars; with ``"1h"`` or ``"5m"`` they
        are ISO times (UTC) of intraday bars. The result is keyed by the symbol in upper case and
        holds only symbols with bars. A symbol with none is put first in the sync's line, so a
        later call finds them.
        """
        wanted = list(dict.fromkeys(s.upper() for s in symbols))
        key = "day" if interval is None else "time"
        found: dict[str, tuple[list[str], list[float]]] = {}
        for symbol in wanted:
            if interval is None:
                rows = self._store._bars(symbol)
            else:
                rows = self._store._intraday(symbol, interval)
            if rows:
                found[symbol] = ([r[key] for r in rows], [r["close"] for r in rows])
        if missing := [s for s in wanted if s not in found]:
            self.request(missing)
        return found

    def history_pending(self, symbols: list[str]) -> set[str]:
        """Return the symbols, in upper case, whose full daily history is still being downloaded.

        The recent bars arrive first, so a symbol can have some bars before its full history is
        stored. A symbol the vendor keeps failing on is not pending, so callers do not wait on it.
        """
        wanted = list(dict.fromkeys(s.upper() for s in symbols))
        states = self._store._states(wanted)
        started = {s for s in wanted if (s, "bars_full") in states}
        waiting = {s for s in started if states[(s, "bars_full")][0] is None}
        failing = {s for s in waiting if states[(s, "bars_full")][1]}
        return (set(wanted) - started) | (waiting - failing)
