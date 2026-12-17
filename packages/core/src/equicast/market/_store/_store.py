"""What the market database holds: latest prices, bars, documents, settings and sync state."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from equicast.market._store._bars import _Bars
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


class _MarketStore(_Bars, _SyncState):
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
                    {r.symbol: _StoredPrice(r.price, r.currency, r.previous_close, r.as_of)
                     for r in rows}
                )
        return found

    def _save_prices(self, prices: dict[str, tuple[Quote, str]]) -> None:
        """Store ``{symbol: (quote, as_of)}`` as the latest prices, in one transaction."""
        from equicast.market._db._models import _PriceTable as T

        fetched = _now()
        with self._database.session() as session:
            for symbol, (quote, as_of) in prices.items():
                session.merge(
                    T(symbol=symbol, price=quote.price, currency=quote.currency,
                      previous_close=quote.previous_close, as_of=as_of, fetched_at=fetched)
                )
            session.commit()

    def _save_document(self, symbol: str, dataset: str, payload: Any) -> None:
        """Store a dataset of a symbol as JSON; dates are kept as ISO text."""
        import json

        from equicast.market._db._models import _DocumentTable as T

        import zlib

        text = zlib.compress(json.dumps(payload, default=_encode).encode())
        with self._database.session() as session:
            session.merge(T(symbol=symbol, dataset=dataset, payload=text, fetched_at=_now()))
            session.commit()

    def _document(self, symbol: str, dataset: str) -> tuple[Any, str] | None:
        """Return a stored dataset and when it was fetched, or ``None`` if there is none."""
        import json
        import zlib

        from equicast.market._db._models import _DocumentTable as T

        with self._database.session() as session:
            row = session.get(T, (symbol, dataset))
            return (json.loads(zlib.decompress(row.payload)), row.fetched_at) if row else None

    def _meta(self, key: str, default: str | None = None) -> str | None:
        """Return a setting or timestamp of the sync."""
        from equicast.market._db._models import _MetaTable as T

        with self._database.session() as session:
            row = session.get(T, key)
            return row.value if row else default

    def _set_meta(self, key: str, value: str) -> None:
        from equicast.market._db._models import _MetaTable as T

        with self._database.session() as session:
            session.merge(T(key=key, value=value))
            session.commit()


def _encode(value: Any) -> Any:
    """Turn what JSON cannot hold (dates, dataclasses) into text or plain dicts."""
    import dataclasses

    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return dataclasses.asdict(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)
