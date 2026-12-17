"""A list the community keeps on GitHub Pages: fetched, kept on disk and shipped as a fallback."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path


def _config_path(config_dir: str, file: str) -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/<config_dir>/<file>``."""
    import os
    from pathlib import Path

    from equicast._db._paths import _APP_DIR, _COMPANY_DIR

    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / _COMPANY_DIR / _APP_DIR / config_dir / file


class CommunityList[T]:
    """A JSON list under one key, downloaded from a URL and kept on disk.

    A copy shipped with the app is used until the first fetch succeeds, and a failed fetch
    never discards what was already stored. Subclasses turn the raw value into ``T`` in
    ``parse``, dropping whatever is malformed.
    """

    KEY = ""

    def __init__(
        self,
        cache_path: Path,
        url: str,
        seed_path: Path,
        max_bytes: int,
        timeout: int,
    ) -> None:
        import threading

        self._path = cache_path
        self._url = url
        self._seed_path = seed_path
        self._max_bytes = max_bytes
        self._timeout = timeout
        self._lock = threading.Lock()
        self._items: T | None = None

    def parse(self, raw: Any) -> T:
        """Return the well-formed part of ``raw``; an empty list if there is none."""
        raise NotImplementedError

    def items(self) -> T:
        """Return the stored list, or the shipped one before the first fetch."""
        with self._lock:
            if self._items is None:
                data = self._read(self._path) or self._read(self._seed_path)
                self._items = self.parse((data or {}).get(self.KEY))
            return self._items

    def refresh(self) -> bool:
        """Fetch the list again; return whether a newer one was stored.

        Best effort: being offline, or the page being unreadable, leaves the stored list as is.
        """
        import json
        from urllib.error import HTTPError, URLError

        from equicast._files import _http_get
        from equicast._logs import _logger

        with self._lock:
            stored = self._read(self._path)
            headers = {"Accept": "application/json", "User-Agent": "equiCast"}
            if etag := (stored or {}).get("etag"):
                headers["If-None-Match"] = str(etag)
            try:
                body, _, etag = _http_get(self._url, self._timeout, self._max_bytes + 1, headers)
                if len(body) > self._max_bytes:
                    _logger.warning("community list %s is too large; keeping the old one", self.KEY)
                    return False
                data = json.loads(body)
            except (HTTPError, URLError, OSError, ValueError) as exc:
                _logger.warning("could not refresh the community list %s: %s", self.KEY, exc)
                return False
            items = self.parse(data.get(self.KEY) if isinstance(data, dict) else None)
            version = data.get("version") if isinstance(data, dict) else None
            self._write({"etag": etag, "version": version, self.KEY: items})
            self._items = items
            return True

    @staticmethod
    def _read(path: Path) -> dict[str, Any] | None:
        import json

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except OSError, ValueError:
            return None
        return data if isinstance(data, dict) else None

    def _write(self, payload: dict[str, Any]) -> None:
        from equicast._files import _write_json_atomic
        from equicast._logs import _logger

        try:
            _write_json_atomic(self._path, payload)
        except OSError:
            _logger.warning("could not save the community list to %s", self._path, exc_info=True)
            return
