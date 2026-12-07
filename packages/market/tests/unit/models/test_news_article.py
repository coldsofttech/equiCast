from datetime import datetime

import pytest

from equicast_market._models import NewsArticle


def test_news_article_defaults() -> None:
    published = datetime(2026, 3, 1, 12)
    article = NewsArticle("Title", "Publisher", "https://x.example/a", published)
    assert article.published == published
    assert article.summary == ""
    assert article.image == ""


def test_news_article_requires_core_fields() -> None:
    with pytest.raises(TypeError):
        NewsArticle("Title")  # type: ignore[call-arg]
