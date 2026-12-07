"""The on-disk store behind the cache: a ``diskcache`` folder that compresses large values."""

from __future__ import annotations

from contextlib import contextmanager
from functools import cache
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Iterator

# The ``mode`` diskcache keeps beside each value (0 none, 1 raw, 2 binary, 3 text, 4 pickle). A
# compressed pickle has a mode of its own, so a plain value can never be mistaken for one.
_MODE_ZLIB = 5


@cache
def _compressed_disk() -> type:
    """Return the ``diskcache`` ``Disk`` that compresses large values with ``zlib``.

    Values stored before compression existed are plain pickles with the usual mode, so they are
    still read as they were.
    """
    import pickle
    import zlib

    from diskcache import UNKNOWN, Disk  # type: ignore[import-untyped]
    from diskcache.core import MODE_BINARY  # type: ignore[import-untyped]

    from equicast_market.config._settings import _COMPRESS_FROM, _COMPRESSION_LEVEL

    class _CompressedDisk(Disk):  # type: ignore[misc]
        """Compress what gets pickled when that is at least ``_COMPRESS_FROM`` bytes long."""

        def store(self, value: Any, read: bool, key: Any = UNKNOWN) -> Any:
            if read or type(value) in (bytes, str, int, float):
                return super().store(value, read, key)
            data = pickle.dumps(value, protocol=self.pickle_protocol)
            if len(data) < _COMPRESS_FROM:
                return super().store(value, read, key)
            squeezed = zlib.compress(data, _COMPRESSION_LEVEL)
            if len(squeezed) >= len(data):
                return super().store(value, read, key)
            size, _, filename, db_value = super().store(squeezed, False, key)
            return size, _MODE_ZLIB, filename, db_value

        def fetch(self, mode: int, filename: Any, value: Any, read: bool) -> Any:
            if mode != _MODE_ZLIB:
                return super().fetch(mode, filename, value, read)
            # Small bytes sit in the database; larger ones are a file of their own.
            data = (
                bytes(value)
                if filename is None
                else super().fetch(MODE_BINARY, filename, None, False)
            )
            return pickle.loads(zlib.decompress(data))  # noqa: S301 - our own cache folder

    return _CompressedDisk


class _DiskStore:
    """A ``diskcache`` folder that keeps no connection open between calls.

    Like the Screener's database, a connection lives only as long as one call, so nothing is left
    open when a user's cache is dropped and the folder can be deleted at any time (Windows will
    not delete an open one).
    """

    def __init__(self, directory: str) -> None:
        self._directory = directory
        # Create the folder now, so a folder that cannot be used fails here.
        with self._open():
            pass

    @contextmanager
    def _open(self) -> Iterator[Any]:
        from diskcache import Cache

        cache = Cache(self._directory, disk=_compressed_disk())
        try:
            yield cache
        finally:
            cache.close()

    def _get(self, key: object) -> Any:
        """Return the value kept under ``key``, or ``None``."""
        with self._open() as cache:
            return cache.get(key)

    def _set(self, key: object, value: object, expire: float | None = None) -> None:
        """Keep a value under ``key`` until ``expire`` seconds from now."""
        with self._open() as cache:
            cache.set(key, value, expire=expire)

    def _clear(self) -> None:
        """Forget everything."""
        with self._open() as cache:
            cache.clear()

    def _close(self) -> None:
        """Do nothing: no connection is held between calls. Kept so callers may close anyway."""
