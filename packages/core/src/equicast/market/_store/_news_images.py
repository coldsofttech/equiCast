"""News thumbnails kept in the market database."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.market._db import _MarketDatabase


def _key_of(url: str) -> str:
    """Return the key a thumbnail is kept under: a hash of its address."""
    import hashlib

    return hashlib.sha256(url.encode()).hexdigest()


class _NewsImages:
    """Reads and writes of the stored news thumbnails."""

    _database: _MarketDatabase

    def _news_image(self, url: str) -> tuple[bytes, str] | None:
        """Return a stored thumbnail and its content type, or ``None`` if there is none."""
        from equicast.market._db._models import _NewsImageTable as T

        with self._database.session() as session:
            row = session.get(T, _key_of(url))
            return (row.image, row.content_type) if row else None

    def _save_news_image(self, url: str, image: bytes, content_type: str) -> None:
        """Keep a thumbnail, and drop those that are too old or beyond the most kept."""
        from datetime import UTC, datetime, timedelta

        from sqlalchemy import delete, func, select

        from equicast.market._db._models import _NewsImageTable as T
        from equicast.market._settings import _MAX_NEWS_STORED, _NEWS_KEEP_DAYS
        from equicast.market._store._state import _now

        cutoff = (datetime.now(UTC) - timedelta(days=_NEWS_KEEP_DAYS)).isoformat(timespec="seconds")
        with self._database.session() as session:
            session.merge(
                T(key=_key_of(url), content_type=content_type, image=image, fetched_at=_now())
            )
            session.flush()
            session.execute(delete(T).where(T.fetched_at < cutoff))
            surplus = (session.scalar(select(func.count()).select_from(T)) or 0) - _MAX_NEWS_STORED
            if surplus > 0:
                oldest = select(T.key).order_by(T.fetched_at).limit(surplus)
                session.execute(delete(T).where(T.key.in_(oldest)))
