"""Bars: daily bars for the long periods, and the finest bars for the recent past only."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from equicast.market._db import _MarketDatabase
    from equicast.market._models import IntradayBar, PriceBar

_EPOCH = date(1970, 1, 1)
_BAR_COLUMNS = ("open", "high", "low", "close", "volume")


def _day_number(day: date) -> int:
    return (day - _EPOCH).days


class _Bars:
    """Daily and intraday bars of the market database; every call opens its own session."""

    _database: _MarketDatabase

    def _save_bars(self, symbol: str, bars: list[PriceBar], since: str | None = None) -> None:
        """Store daily bars in bulk, replacing any held for the same days.

        With ``since`` (an ISO date) only bars from that day on are written, as the older ones
        are already stored.
        """
        from equicast.market._db._models import _DailyBarTable as T
        from equicast.market._store._upsert import _upsert_chunks

        rows = [
            {
                "symbol": symbol,
                "day_number": _day_number(b.day),
                "open": b.open,
                "high": b.high,
                "low": b.low,
                "close": b.close,
                "volume": b.volume,
            }
            for b in bars
            if since is None or b.day.isoformat() >= since
        ]
        with self._database.session() as session:
            _upsert_chunks(session, T, rows, ("symbol", "day_number"), _BAR_COLUMNS)

    def _bars(self, symbol: str, since: str | None = None) -> list[dict[str, Any]]:
        """Return the stored daily bars of a symbol, oldest first, from ``since`` (an ISO date)."""
        from sqlalchemy import select

        from equicast.market._db._models import _DailyBarTable as T

        query = select(T).where(T.symbol == symbol).order_by(T.day_number)
        if since:
            query = query.where(T.day_number >= _day_number(date.fromisoformat(since)))
        with self._database.session() as session:
            return [
                {
                    "day": (_EPOCH + timedelta(days=r.day_number)).isoformat(),
                    "open": r.open,
                    "high": r.high,
                    "low": r.low,
                    "close": r.close,
                    "volume": r.volume,
                }
                for r in session.scalars(query)
            ]

    def _save_intraday(
        self, symbol: str, interval: str, bars: list[IntradayBar], keep_days: int
    ) -> tuple[str | None, str | None]:
        """Store the bars of the last ``keep_days`` days and delete older ones of the same size.

        Return the ``(oldest, newest)`` time kept, as ISO text, or ``(None, None)`` if none.
        """
        from sqlalchemy import delete

        from equicast.market._db._models import _IntradayBarTable as T
        from equicast.market._store._upsert import _upsert_chunks

        cutoff = int((datetime.now(UTC) - timedelta(days=keep_days)).timestamp())
        rows = [
            {
                "symbol": symbol,
                "interval": interval,
                "at_epoch_s": int(b.time.timestamp()),
                "open": b.open,
                "high": b.high,
                "low": b.low,
                "close": b.close,
                "volume": b.volume,
            }
            for b in bars
            if b.time.timestamp() >= cutoff
        ]
        with self._database.session() as session:
            session.execute(
                delete(T).where(T.symbol == symbol, T.interval == interval, T.at_epoch_s < cutoff)
            )
            _upsert_chunks(session, T, rows, ("symbol", "interval", "at_epoch_s"), _BAR_COLUMNS)
        if not rows:
            return None, None
        stamps = [cast("float", r["at_epoch_s"]) for r in rows]
        first, last = (
            datetime.fromtimestamp(t, UTC).isoformat() for t in (min(stamps), max(stamps))
        )
        return first, last

    def _intraday(self, symbol: str, interval: str) -> list[dict[str, Any]]:
        """Return the stored intraday bars of a symbol, oldest first."""
        from sqlalchemy import select

        from equicast.market._db._models import _IntradayBarTable as T

        query = select(T).where(T.symbol == symbol, T.interval == interval).order_by(T.at_epoch_s)
        with self._database.session() as session:
            return [
                {
                    "time": datetime.fromtimestamp(r.at_epoch_s, UTC).isoformat(),
                    "open": r.open,
                    "high": r.high,
                    "low": r.low,
                    "close": r.close,
                    "volume": r.volume,
                }
                for r in session.scalars(query)
            ]
