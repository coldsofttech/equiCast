"""Bars: daily bars for the long periods, and the finest bars for the recent past only."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.market._db import _MarketDatabase
    from equicast.market._models import IntradayBar, PriceBar

_EPOCH = date(1970, 1, 1)
_CHUNK = 500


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
        from sqlalchemy.dialects.sqlite import insert

        from equicast.market._db._models import _DailyBarTable as T

        rows = [
            {"symbol": symbol, "day": _day_number(b.day), "open": b.open, "high": b.high,
             "low": b.low, "close": b.close, "volume": b.volume}
            for b in bars
            if since is None or b.day.isoformat() >= since
        ]
        with self._database.session() as session:
            for start in range(0, len(rows), _CHUNK):
                statement = insert(T).values(rows[start : start + _CHUNK])
                columns = {c: statement.excluded[c] for c in ("open", "high", "low", "close", "volume")}
                session.execute(statement.on_conflict_do_update(index_elements=["symbol", "day"], set_=columns))
            session.commit()

    def _bars(self, symbol: str, since: str | None = None) -> list[dict[str, Any]]:
        """Return the stored daily bars of a symbol, oldest first, from ``since`` (an ISO date)."""
        from sqlalchemy import select

        from equicast.market._db._models import _DailyBarTable as T

        query = select(T).where(T.symbol == symbol).order_by(T.day)
        if since:
            query = query.where(T.day >= _day_number(date.fromisoformat(since)))
        with self._database.session() as session:
            return [
                {"day": (_EPOCH + timedelta(days=r.day)).isoformat(), "open": r.open,
                 "high": r.high, "low": r.low, "close": r.close, "volume": r.volume}
                for r in session.scalars(query)
            ]

    def _save_intraday(
        self, symbol: str, interval: str, bars: list[IntradayBar], keep_days: int
    ) -> tuple[str | None, str | None]:
        """Store the bars of the last ``keep_days`` days and delete older ones of the same size.

        Return the ``(oldest, newest)`` time kept, as ISO text, or ``(None, None)`` if none.
        """
        from sqlalchemy import delete
        from sqlalchemy.dialects.sqlite import insert

        from equicast.market._db._models import _IntradayBarTable as T

        cutoff = int((datetime.now(UTC) - timedelta(days=keep_days)).timestamp())
        rows = [
            {"symbol": symbol, "interval": interval, "at": int(b.time.timestamp()),
             "open": b.open, "high": b.high, "low": b.low, "close": b.close, "volume": b.volume}
            for b in bars
            if b.time.timestamp() >= cutoff
        ]
        with self._database.session() as session:
            session.execute(
                delete(T).where(T.symbol == symbol, T.interval == interval, T.at < cutoff)
            )
            for start in range(0, len(rows), _CHUNK):
                statement = insert(T).values(rows[start : start + _CHUNK])
                columns = {c: statement.excluded[c] for c in ("open", "high", "low", "close", "volume")}
                session.execute(
                    statement.on_conflict_do_update(
                        index_elements=["symbol", "interval", "at"], set_=columns
                    )
                )
            session.commit()
        if not rows:
            return None, None
        stamps = [r["at"] for r in rows]
        return tuple(datetime.fromtimestamp(t, UTC).isoformat() for t in (min(stamps), max(stamps)))  # type: ignore[return-value]

    def _intraday(self, symbol: str, interval: str) -> list[dict[str, Any]]:
        """Return the stored intraday bars of a symbol, oldest first."""
        from sqlalchemy import select

        from equicast.market._db._models import _IntradayBarTable as T

        query = select(T).where(T.symbol == symbol, T.interval == interval).order_by(T.at)
        with self._database.session() as session:
            return [
                {"time": datetime.fromtimestamp(r.at, UTC).isoformat(), "open": r.open,
                 "high": r.high, "low": r.low, "close": r.close, "volume": r.volume}
                for r in session.scalars(query)
            ]
