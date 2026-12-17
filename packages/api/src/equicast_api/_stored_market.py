"""The market data the allocation endpoints use, read from the market database only.

Nothing here waits on the vendor. A symbol whose data is not stored yet is queued for the market
sync and counted as missing, so the endpoint answers with what it has and ``pending`` set, and the
caller asks again shortly.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast.market import FundHoldings, InstrumentDetails, Snapshot


def _upper(symbols: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(s.upper() for s in symbols))


class StoredMarket:
    """Answers what sector allocation asks of a market, from the market database."""

    def __init__(self, symbols: Iterable[str]) -> None:
        from equicast_api import _market_sync

        self.pending = False
        wanted = _upper(symbols)
        self._instruments = _market_sync.stored_instruments(wanted)
        self._pending_if(any(s not in self._instruments for s in wanted))
        kinds = {s: self._instruments.get(s, ("", ""))[0].upper() for s in wanted}
        equities = [s for s, kind in kinds.items() if kind == "EQUITY"]
        funds = [s for s, kind in kinds.items() if kind in ("ETF", "MUTUALFUND")]
        self._profiles = _market_sync.stored_profiles(equities)
        self._holdings = _market_sync.stored_fund_holdings(funds)
        self._pending_if(any(s not in self._profiles for s in equities))
        self._pending_if(any(s not in self._holdings for s in funds))

    def _pending_if(self, missing: bool) -> None:
        self.pending = self.pending or missing

    def details(self, symbol: str) -> InstrumentDetails | None:
        """Return the stored kind and name of the symbol, or ``None`` if not stored yet."""
        from equicast.market import InstrumentDetails

        stored = self._instruments.get(symbol.upper())
        return InstrumentDetails(symbol, name=stored[1], quote_type=stored[0]) if stored else None

    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        """Return the sector and industry of each symbol whose profile is stored."""
        from equicast.market import Snapshot

        found = [(s, self._profiles.get(s.upper())) for s in symbols]
        return [Snapshot(s, sector=p[0], industry=p[1]) for s, p in found if p is not None]

    def fund_holdings(self, symbol: str) -> FundHoldings | None:
        """Return what the fund holds; raise if not stored yet, so it is unavailable."""
        from equicast.errors import MarketDataError

        key = symbol.upper()
        if key not in self._holdings:
            raise MarketDataError("the fund's holdings are not stored yet")
        return self._holdings[key]
