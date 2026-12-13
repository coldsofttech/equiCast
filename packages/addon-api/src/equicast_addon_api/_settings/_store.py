"""A small key-value store in one JSON file."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path


class JsonSettings:
    """A key-value store in one JSON file, readable by its owner only.

    A missing or damaged file reads as empty. A damaged file is kept as ``<name>.bak`` before the
    next write replaces it. Writes are atomic and take a lock, so concurrent writers do not lose
    each other's changes.
    """

    def __init__(self, path: Path) -> None:
        self._path = path

    def get(self, key: str, default: Any = None) -> Any:
        """Return the value of ``key``, or ``default`` when it is not set."""
        from equicast_addon_api._settings._files import _load

        try:
            data = _load(self._path)
        except OSError:
            return default
        return default if data is None else data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Store ``value``, which must be JSON serialisable, under ``key``."""
        from equicast_addon_api._settings._files import _load, _save, _set_aside
        from equicast_addon_api._settings._lock import _locked

        with _locked(self._path):
            data = _load(self._path)
            if data is None:
                _set_aside(self._path)
                data = {}
            data[key] = value
            _save(self._path, data)

    def reset(self, key: str) -> None:
        """Remove ``key``. Does nothing when it is not set."""
        from equicast_addon_api._settings._files import _load, _save
        from equicast_addon_api._settings._lock import _locked

        if not self._path.exists():
            return
        with _locked(self._path):
            data = _load(self._path)
            if data is not None and key in data:
                del data[key]
                _save(self._path, data)


class _NoSettings(JsonSettings):
    """The empty, read-only store used when there is no host."""

    def __init__(self) -> None:
        pass

    def get(self, key: str, default: Any = None) -> Any:
        return default

    def set(self, key: str, value: Any) -> None:
        pass

    def reset(self, key: str) -> None:
        pass
