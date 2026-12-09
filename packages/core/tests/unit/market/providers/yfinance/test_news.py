from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from equicast.errors import MarketDataError
from equicast.market import NewsArticle
from equicast.market._hosts import _allowed_hosts
from equicast.market.providers.yfinance._news import _article, _load_news

from .conftest import FakeTickerObject


@pytest.fixture(autouse=True)
def _app_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the learned image hosts in a temporary folder."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))


def _item(**content: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "title": "Apple rises",
        "pubDate": "2026-03-02T14:30:00Z",
        "canonicalUrl": {"url": "https://news.example.com/a"},
        "provider": {"displayName": "Example News"},
        "summary": "A summary",
    }
    base.update(content)
    return {"id": "1", "content": base}


# --- _article -----------------------------------------------------------------------------------


def test_article_is_built_from_the_content() -> None:
    assert _article(_item()) == NewsArticle(
        title="Apple rises",
        publisher="Example News",
        url="https://news.example.com/a",
        published=datetime(2026, 3, 2, 14, 30, tzinfo=UTC),
        summary="A summary",
        image="",
    )


def test_article_accepts_a_flat_item() -> None:
    flat = _item()["content"]
    assert _article(flat) == _article(_item())


def test_text_is_stripped() -> None:
    article = _article(_item(title="  Padded  ", summary=" s ", provider={"displayName": " P "}))
    assert article is not None
    assert (article.title, article.summary, article.publisher) == ("Padded", "s", "P")


def test_click_through_url_is_the_fallback() -> None:
    article = _article(_item(canonicalUrl=None, clickThroughUrl={"url": "https://x.example/c"}))
    assert article is not None
    assert article.url == "https://x.example/c"


def test_a_plain_link_string_is_accepted() -> None:
    article = _article(_item(canonicalUrl="https://x.example/plain"))
    assert article is not None
    assert article.url == "https://x.example/plain"


def test_display_time_is_the_fallback_date() -> None:
    article = _article(_item(pubDate=None, displayTime="2026-03-03T10:00:00Z"))
    assert article is not None
    assert article.published == datetime(2026, 3, 3, 10, tzinfo=UTC)


def test_a_date_with_an_offset_is_kept() -> None:
    article = _article(_item(pubDate="2026-03-02T14:30:00+02:00"))
    assert article is not None
    assert article.published.utcoffset() is not None


@pytest.mark.parametrize(
    "overrides",
    [
        {"title": ""},
        {"title": None},
        {"title": "   "},
        {"pubDate": None},
        {"pubDate": ""},
        {"pubDate": "not a date"},
        {"canonicalUrl": None},
        {"canonicalUrl": {}},
        {"canonicalUrl": {"url": ""}},
        {"canonicalUrl": {"url": "ftp://x.example/a"}},
        {"canonicalUrl": {"url": "javascript:alert(1)"}},
        {"canonicalUrl": {"url": "/relative/path"}},
    ],
)
def test_incomplete_items_are_dropped(overrides: dict[str, Any]) -> None:
    assert _article(_item(**overrides)) is None


def test_plain_http_links_are_accepted() -> None:
    article = _article(_item(canonicalUrl={"url": "http://x.example/a"}))
    assert article is not None


def test_missing_optional_fields_are_empty() -> None:
    article = _article(_item(summary=None, provider=None))
    assert article is not None
    assert (article.summary, article.publisher, article.image) == ("", "", "")


def test_the_largest_thumbnail_is_chosen() -> None:
    resolutions = [
        {"url": "https://img.example/big.jpg", "width": 800},
        {"url": "https://img.example/small.jpg", "width": 100},
        {"url": "https://img.example/none.jpg"},
    ]
    article = _article(_item(thumbnail={"resolutions": resolutions}))
    assert article is not None
    assert article.image == "https://img.example/big.jpg"


def test_the_original_url_is_the_thumbnail_fallback() -> None:
    article = _article(_item(thumbnail={"originalUrl": "https://img.example/orig.jpg"}))
    assert article is not None
    assert article.image == "https://img.example/orig.jpg"


def test_a_plain_thumbnail_url_is_used() -> None:
    article = _article(_item(thumbnail={"url": "https://img.example/t.jpg"}))
    assert article is not None
    assert article.image == "https://img.example/t.jpg"


@pytest.mark.parametrize("image", ["http://img.example/a.jpg", "data:image/png;base64,AA", "x"])
def test_only_https_images_are_kept(image: str) -> None:
    article = _article(_item(thumbnail={"originalUrl": image}))
    assert article is not None
    assert article.image == ""


# --- _load_news ----------------------------------------------------------------------------------


def test_news_is_listed_in_the_vendors_order(ticker: FakeTickerObject) -> None:
    ticker.results["get_news"] = [
        _item(title="First"),
        _item(title="Second", canonicalUrl={"url": "https://news.example.com/b"}),
    ]
    assert [a.title for a in _load_news("AAPL")] == ["First", "Second"]


def test_a_hundred_articles_are_requested(ticker: FakeTickerObject) -> None:
    _load_news("SAP.DE")
    assert ticker.symbol == "SAP.DE"
    assert ticker.calls == [("get_news", {"count": 100})]


@pytest.mark.parametrize("answer", [None, []])
def test_no_news_gives_an_empty_list(ticker: FakeTickerObject, answer: Any) -> None:
    ticker.results["get_news"] = answer
    assert _load_news("X") == []


def test_unusable_items_are_dropped(ticker: FakeTickerObject) -> None:
    ticker.results["get_news"] = ["text", None, 5, _item(title=""), _item(title="Good")]
    assert [a.title for a in _load_news("X")] == ["Good"]


def test_image_hosts_are_remembered(ticker: FakeTickerObject) -> None:
    ticker.results["get_news"] = [
        _item(thumbnail={"originalUrl": "https://thumbs.example.com/a.jpg"})
    ]
    assert "thumbs.example.com" not in _allowed_hosts()
    _load_news("X")
    assert "thumbs.example.com" in _allowed_hosts()


def test_articles_without_images_remember_nothing(ticker: FakeTickerObject) -> None:
    ticker.results["get_news"] = [_item()]
    _load_news("X")
    assert _allowed_hosts() == frozenset({"media.zenfs.com", "s.yimg.com"})


def test_a_vendor_failure_raises(ticker: FakeTickerObject) -> None:
    error = OSError("down")
    ticker.fail["get_news"] = error
    with pytest.raises(MarketDataError, match="could not load the news") as caught:
        _load_news("X")
    assert caught.value.__cause__ is error
