"""What allocation needs from the market database: profiles, market caps and fund holdings."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast.market._db import _MarketDatabase
    from equicast.market._models import FundHoldings

_CHUNK = 500


class _Allocation:
    """Reads and writes of the tables that sector, market cap and asset allocation use."""

    _database: _MarketDatabase

    def _profiles(self, symbols: Iterable[str]) -> dict[str, tuple[str, str]]:
        """Return the stored ``(sector, industry)`` of each symbol that has a profile."""
        from sqlalchemy import select

        from equicast.market._db._models import _ProfileTable as T

        wanted, found = list(symbols), {}
        with self._database.session() as session:
            for start in range(0, len(wanted), _CHUNK):
                query = select(T.symbol, T.sector, T.industry).where(
                    T.symbol.in_(wanted[start : start + _CHUNK])
                )
                found.update({r.symbol: (r.sector, r.industry) for r in session.execute(query)})
        return found

    def _exchanges(self, symbols: Iterable[str]) -> dict[str, str]:
        """Return the stored exchange of each symbol that has one."""
        from sqlalchemy import select

        from equicast.market._db._models import _InstrumentTable as T

        wanted, found = list(symbols), {}
        with self._database.session() as session:
            for start in range(0, len(wanted), _CHUNK):
                query = select(T.symbol, T.exchange).where(
                    T.symbol.in_(wanted[start : start + _CHUNK]), T.exchange != ""
                )
                found.update({r.symbol: r.exchange for r in session.execute(query)})
        return found

    def _documents(self, dataset: str, symbols: list[str]) -> dict[str, Any]:
        """Return the stored JSON of a dataset for each of the symbols that has it."""
        import json
        import zlib

        from sqlalchemy import select

        from equicast.market._db._models import _DocumentTable as T

        found: dict[str, Any] = {}
        with self._database.session() as session:
            for start in range(0, len(symbols), _CHUNK):
                query = select(T.symbol, T.payload).where(
                    T.dataset == dataset, T.symbol.in_(symbols[start : start + _CHUNK])
                )
                rows = session.execute(query)
                found.update({r.symbol: json.loads(zlib.decompress(r.payload)) for r in rows})
        return found

    def _market_caps(self, symbols: Iterable[str]) -> dict[str, float | None]:
        """Return the stored market cap of each symbol, or net assets for an ETF or fund.

        A symbol is left out until its instrument has been fetched from the vendor (a row only
        an import made is stored as already expired); one the vendor reports no figure for is
        ``None``.
        """
        from sqlalchemy import select

        from equicast.market._db._models import _InstrumentTable as T

        wanted, found = list(symbols), {}
        with self._database.session() as session:
            for start in range(0, len(wanted), _CHUNK):
                query = select(T.symbol, T.market_cap).where(
                    T.symbol.in_(wanted[start : start + _CHUNK]), T.expires_at > T.fetched_at
                )
                found.update({r.symbol: r.market_cap for r in session.execute(query)})
        return found

    def _fund_holdings(self, symbols: Iterable[str]) -> dict[str, FundHoldings | None]:
        """Return what each fund holds; a fund the vendor has no figures for is ``None``."""
        import json

        from sqlalchemy import select

        from equicast.market._db._models import _FundHoldingsTable as T

        wanted, found = list(symbols), {}
        with self._database.session() as session:
            for start in range(0, len(wanted), _CHUNK):
                query = select(T.symbol, T.holdings).where(
                    T.symbol.in_(wanted[start : start + _CHUNK])
                )
                rows = session.execute(query)
                found.update({r.symbol: _holdings_of(json.loads(r.holdings)) for r in rows})
        return found

    def _save_fund_holdings(self, symbol: str, holdings: FundHoldings | None) -> None:
        """Store what a fund holds; ``None`` is kept too, so the fund is not asked for again."""
        import json

        from equicast.market._db._models import _FundHoldingsTable as T
        from equicast.market._store._state import _now
        from equicast.market._store._store import _encode

        body = json.dumps(holdings, default=_encode) if holdings is not None else "{}"
        as_of = holdings.as_of.isoformat() if holdings is not None and holdings.as_of else ""
        with self._database.session() as session:
            session.merge(T(symbol=symbol, holdings=body, as_of=as_of, fetched_at=_now()))


def _holdings_of(data: dict[str, Any]) -> FundHoldings | None:
    from datetime import date

    from equicast.market._models import AssetAllocation, FundHolding, FundHoldings, SectorWeight

    if not data:
        return None
    assets = data.get("asset_allocation")
    return FundHoldings(
        top_holdings=tuple(FundHolding(**h) for h in data.get("top_holdings") or ()),
        sector_weights=tuple(SectorWeight(**w) for w in data.get("sector_weights") or ()),
        asset_allocation=AssetAllocation(**assets) if assets else None,
        as_of=date.fromisoformat(data["as_of"]) if data.get("as_of") else None,
    )
