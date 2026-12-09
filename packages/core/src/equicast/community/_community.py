"""A list the community keeps on GitHub Pages: fetched, kept on disk and shipped as a fallback."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Generic, TypeVar

_T = TypeVar("_T")

if TYPE_CHECKING:
    from pathlib import Path


def _config_path(config_dir: str, file: str) -> Path:
    """Return ``<local app data>/ColdSoft Technologies/equiCast/<config_dir>/<file>``."""
    import os
    from pathlib import Path

    from equicast._db._paths import _APP_DIR, _COMPANY_DIR

    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / _COMPANY_DIR / _APP_DIR / config_dir / file


class CommunityList(Generic[_T]):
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
        self._items: _T | None = None

    def parse(self, raw: Any) -> _T:
        """Return the well-formed part of ``raw``; an empty list if there is none."""
        raise NotImplementedError

    def items(self) -> _T:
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
        from urllib.request import Request, urlopen

        from equicast._logs import _logger

        with self._lock:
            stored = self._read(self._path)
            headers = {"Accept": "application/json", "User-Agent": "equiCast"}
            if etag := (stored or {}).get("etag"):
                headers["If-None-Match"] = str(etag)
            try:
                request = Request(self._url, headers=headers)  # noqa: S310 - fixed https address
                with urlopen(request, timeout=self._timeout) as response:  # noqa: S310
                    body = response.read(self._max_bytes + 1)
                    etag = response.headers.get("ETag")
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
        except (OSError, ValueError):
            return None
        return data if isinstance(data, dict) else None

    def _write(self, payload: dict[str, Any]) -> None:
        import json

        from equicast._logs import _logger

        temp = self._path.with_suffix(".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            temp.replace(self._path)
        except OSError:
            _logger.warning("could not save the community list to %s", self._path, exc_info=True)
            return
