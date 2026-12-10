"""Tests for the news models."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import (
    NewsArticleResponse,
    NewsResponse,
)

NOW = datetime(2026, 3, 2, 12, tzinfo=UTC)


def test_an_article() -> None:
    body = NewsArticleResponse(title="t", url="https://x.example", published=NOW)
    assert (body.publisher, body.summary, body.image) == ("", "", "")


@pytest.mark.parametrize(
    ("field", "limit"),
    [("title", 500), ("publisher", 200), ("url", 2000), ("summary", 2000), ("image", 2000)],
)
def test_an_article_is_limited(field: str, limit: int) -> None:
    base = {"title": "t", "url": "u", "published": NOW}
    NewsArticleResponse(**{**base, field: "x" * limit})  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        NewsArticleResponse(**{**base, field: "x" * (limit + 1)})  # type: ignore[arg-type]


@pytest.mark.parametrize("missing", ["title", "url", "published"])
def test_an_article_needs_a_title_a_link_and_a_date(missing: str) -> None:
    data = {"title": "t", "url": "u", "published": NOW}
    del data[missing]
    with pytest.raises(ValidationError):
        NewsArticleResponse(**data)  # type: ignore[arg-type]


def test_news_holds_a_list_of_articles() -> None:
    article = NewsArticleResponse(title="t", url="u", published=NOW)
    assert NewsResponse(articles=[article]).articles == [article]
    assert NewsResponse(articles=[]).articles == []
