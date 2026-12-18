"""News thumbnails are kept in the market database."""

from pathlib import Path

import pytest

from equicast.market import MarketSync
from equicast.market._db import _MarketDatabase
from equicast.market._store import _MarketStore


@pytest.fixture
def store(tmp_path: Path) -> _MarketStore:
    return _MarketStore(_MarketDatabase(tmp_path / "market" / "market.db"))


def test_a_thumbnail_is_kept_and_read_back(store: _MarketStore) -> None:
    sync = MarketSync(store, object(), lambda: [])
    assert sync.news_image("https://s.yimg.com/a.jpg") is None
    sync.keep_news_image("https://s.yimg.com/a.jpg", b"jpegdata", "image/jpeg")
    assert sync.news_image("https://s.yimg.com/a.jpg") == (b"jpegdata", "image/jpeg")
    assert sync.news_image("https://s.yimg.com/b.jpg") is None


def test_only_the_newest_thumbnails_are_kept(
    store: _MarketStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("equicast.market._settings._MAX_NEWS_STORED", 2)
    for name in ("a", "b", "c"):
        store._save_news_image(f"https://x/{name}.jpg", name.encode(), "image/jpeg")
    kept = [store._news_image(f"https://x/{name}.jpg") is not None for name in ("a", "b", "c")]
    assert sum(kept) == 2
