"""The store behind the cache: a table of the market database that compresses large values."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path

    from equicast.market._db import _MarketDatabase

# The byte kept in front of each value, so a plain value can never be mistaken for a compressed one.
_PLAIN = b"p"
_ZLIB = b"z"


def _pack(value: object) -> bytes:
    """Pickle a value, compressing it when that is at least ``_COMPRESS_FROM`` bytes long."""
    import pickle
    import zlib

    from equicast.market._settings import _COMPRESS_FROM, _COMPRESSION_LEVEL

    data = pickle.dumps(value, protocol=pickle.HIGHEST_PROTOCOL)
    if len(data) >= _COMPRESS_FROM:
        squeezed = zlib.compress(data, _COMPRESSION_LEVEL)
        if len(squeezed) < len(data):
            return _ZLIB + squeezed
    return _PLAIN + data


def _unpack(blob: bytes) -> Any:
    import pickle
    import zlib

    data = zlib.decompress(blob[1:]) if blob[:1] == _ZLIB else blob[1:]
    return pickle.loads(data)  # noqa: S301 - our own database


class _DbStore:
    """The cache's answers, kept in the market database and held open by no connection.

    The database file may be deleted at any time; it is made afresh and the cache starts empty.
    A cache that cannot be read or written never breaks a lookup: it answers as if it were empty.
    """

    def __init__(self, directory: Path) -> None:
        from equicast._config import _catalog as catalog
        from equicast.market._db import _MarketDatabase

        self._directory = directory
        _remove_legacy_cache(directory)
        self._database: _MarketDatabase = _MarketDatabase(
            directory / catalog._section("workspace", catalog._PATHS)["market_db"]
        )

    def _get(self, key: object) -> Any:
        """Return the value kept under ``key``, or ``None``."""
        import time

        from sqlalchemy.exc import SQLAlchemyError

        from equicast.market._db._models import _CacheTable as T

        try:
            with self._database.session() as session:
                row = session.get(T, repr(key))
                if row is None:
                    return None
                if row.expires_at is not None and row.expires_at <= time.time():
                    session.delete(row)
                    session.commit()
                    return None
                return _unpack(row.value)
        except SQLAlchemyError:
            self._rebuild()
            return None

    def _set(self, key: object, value: object, expire: float | None = None) -> None:
        """Keep a value under ``key`` until ``expire`` seconds from now."""
        import time

        from sqlalchemy.exc import SQLAlchemyError

        from equicast.market._db._models import _CacheTable as T

        try:
            with self._database.session() as session:
                session.merge(
                    T(
                        key=repr(key),
                        value=_pack(value),
                        expires_at=None if expire is None else time.time() + expire,
                    )
                )
                session.commit()
        except SQLAlchemyError:
            self._rebuild()

    def _clear(self) -> None:
        """Forget everything."""
        from sqlalchemy import delete

        from equicast.market._db._models import _CacheTable as T

        with self._database.session() as session:
            session.execute(delete(T))
            session.commit()

    def _rebuild(self) -> None:
        """Recreate a database that was deleted; the next lookup then works, this one is a miss."""
        from contextlib import suppress

        from sqlalchemy.exc import SQLAlchemyError

        with suppress(SQLAlchemyError):
            self._database.ensure()

    def _close(self) -> None:
        """Do nothing: no connection is held between calls. Kept so callers may close anyway."""


def _remove_legacy_cache(directory: Path) -> None:
    """Delete what the cache used to keep in a folder of its own (a ``diskcache`` folder)."""
    import re
    import shutil

    if not directory.is_dir():
        return
    for entry in directory.iterdir():
        try:
            if entry.is_file() and entry.name.startswith("cache.db"):
                entry.unlink()
            elif entry.is_dir() and re.fullmatch(r"[0-9a-f]{2}", entry.name):
                shutil.rmtree(entry)
        except OSError:
            continue
