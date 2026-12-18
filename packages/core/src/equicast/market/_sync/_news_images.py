"""News thumbnails read from and kept in the market database."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from equicast.market._store import _MarketStore


class _NewsImageReader:
    """Reads of the stored news thumbnails, and a way to keep one the page just fetched."""

    _store: _MarketStore

    def news_image(self, url: str) -> tuple[bytes, str] | None:
        """Return the stored thumbnail at an address and its content type, or ``None``.

        Nothing is fetched: on a miss the caller asks the site, then calls :meth:`keep_news_image`.
        """
        return self._store._news_image(url)

    def keep_news_image(self, url: str, image: bytes, content_type: str) -> None:
        """Keep a thumbnail, so it is not fetched from its site again."""
        self._store._save_news_image(url, image, content_type)
