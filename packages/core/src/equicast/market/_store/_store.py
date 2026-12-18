"""What the market database holds: latest prices, bars, documents, settings and sync state."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from equicast.market._store._allocation import _Allocation
from equicast.market._store._bars import _Bars
from equicast.market._store._icons import _IconSites
from equicast.market._store._news_images import _NewsImages
from equicast.market._store._state import _now, _SyncState

if TYPE_CHECKING:
    from collections.abc import Iterable

    from equicast.market._models import Quote


@dataclass(frozen=True)
class _StoredPrice:
    """A stored latest price with when the vendor reported it."""

    price: float
    currency: str
    previous_close: float | None
    as_of: str


class _MarketStore(_Bars, _Allocation, _IconSites, _NewsImages, _SyncState):
    """Reads and writes of one :class:`_MarketDatabase`; every call opens its own session."""

    def _prices(self, symbols: Iterable[str]) -> dict[str, _StoredPrice]:
        """Return the stored latest price of each symbol that has one, keyed by the symbol."""
        from sqlalchemy import select

        from equicast.market._db._models import _PriceTable as T

        wanted, found = list(symbols), {}
        with self._database.session() as session:
            for start in range(0, len(wanted), 500):
                rows = session.scalars(select(T).where(T.symbol.in_(wanted[start : start + 500])))
                found.update(
                    {
                        r.symbol: _StoredPrice(r.price, r.currency, r.previous_close, r.as_of)
                        for r in rows
                    }
                )
        return found

    def _save_prices(self, prices: dict[str, tuple[Quote, str]]) -> None:
        """Store ``{symbol: (quote, as_of)}`` as the latest prices, in one transaction."""
        from equicast.market._db._models import _PriceTable as T

        fetched = _now()
        with self._database.session() as session:
            for symbol, (quote, as_of) in prices.items():
                session.merge(
                    T(
                        symbol=symbol,
                        price=quote.price,
                        currency=quote.currency,
                        previous_close=quote.previous_close,
                        as_of=as_of,
                        fetched_at=fetched,
                    )
                )

    def _save_document(self, symbol: str, dataset: str, payload: Any) -> None:
        """Store a dataset of a symbol as JSON; dates are kept as ISO text."""
        import json
        import zlib

        from equicast.market._db._models import _DocumentTable as T

        text = zlib.compress(json.dumps(payload, default=_encode).encode())
        with self._database.session() as session:
            session.merge(T(symbol=symbol, dataset=dataset, payload=text, fetched_at=_now()))

    def _document(self, symbol: str, dataset: str) -> tuple[Any, str] | None:
        """Return a stored dataset and when it was fetched, or ``None`` if there is none."""
        import json
        import zlib

        from equicast.market._db._models import _DocumentTable as T

        with self._database.session() as session:
            row = session.get(T, (symbol, dataset))
            return (json.loads(zlib.decompress(row.payload)), row.fetched_at) if row else None

    def _instruments(self, symbols: Iterable[str]) -> dict[str, tuple[str, str]]:
        """Return the stored ``(quote_type, name)`` of each symbol that has an instrument."""
        from sqlalchemy import select

        from equicast.market._db._models import _InstrumentTable as T

        wanted, found = list(symbols), {}
        with self._database.session() as session:
            for start in range(0, len(wanted), 500):
                chunk = wanted[start : start + 500]
                query = select(T.symbol, T.quote_type, T.name).where(T.symbol.in_(chunk))
                rows = session.execute(query)
                found.update({r.symbol: (r.quote_type, r.name) for r in rows})
        return found

    def _fund_categories(self, symbols: Iterable[str]) -> dict[str, str]:
        """Return the stored category of each symbol whose fund facts were fetched ("" if none)."""
        import json
        import zlib

        from sqlalchemy import select

        from equicast.market._db._models import _DocumentTable as T

        wanted, found = list(symbols), {}
        with self._database.session() as session:
            for start in range(0, len(wanted), 500):
                chunk = wanted[start : start + 500]
                query = select(T.symbol, T.payload).where(
                    T.dataset == "fund_facts", T.symbol.in_(chunk)
                )
                rows = session.execute(query)
                found.update(
                    {
                        r.symbol: json.loads(zlib.decompress(r.payload)).get("category") or ""
                        for r in rows
                    }
                )
        return found

    def _meta(self, key: str, default: str | None = None) -> str | None:
        """Return a setting or timestamp of the sync."""
        from equicast.market._db._models import _MetaTable as T

        with self._database.session() as session:
            row = session.get(T, key)
            return row.value if row else default

    def _set_meta(self, key: str, value: str) -> None:
        from sqlalchemy.dialects.sqlite import insert

        from equicast.market._db._models import _MetaTable as T

        statement = insert(T).values(key=key, value=value)
        with self._database.session() as session:
            session.execute(
                statement.on_conflict_do_update(index_elements=["key"], set_={"value": value})
            )


def _encode(value: Any) -> Any:
    """Turn what JSON cannot hold (dates, dataclasses) into text or plain dicts."""
    import dataclasses

    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return dataclasses.asdict(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)
