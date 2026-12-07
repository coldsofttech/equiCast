"""Loads the recent news Yahoo Finance has for an instrument."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast_market import NewsArticle


def _article(item: dict[str, Any]) -> NewsArticle | None:
    """Turn one Yahoo news item into an article, or ``None`` if it has no title, link or date."""
    from datetime import datetime

    from equicast_market import NewsArticle
    from equicast_market.values import text

    content = item.get("content") or item
    link = content.get("canonicalUrl") or content.get("clickThroughUrl") or {}
    url = text(link.get("url") if isinstance(link, dict) else link or content.get("link"))
    title = text(content.get("title"))
    stamp = text(content.get("pubDate") or content.get("displayTime"))
    if not (url.startswith(("http://", "https://")) and title and stamp):
        return None
    try:
        published = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return None
    provider = content.get("provider") or {}
    thumbnail = content.get("thumbnail") or {}
    sizes = sorted(thumbnail.get("resolutions") or [], key=lambda size: size.get("width") or 0)
    image = text((sizes[-1] if sizes else thumbnail).get("url") or thumbnail.get("originalUrl"))
    return NewsArticle(
        title=title,
        publisher=text(provider.get("displayName")),
        url=url,
        published=published,
        summary=text(content.get("summary")),
        image=image if image.startswith("https://") else "",
    )


def load_news(symbol: str) -> list[NewsArticle]:
    """Return the recent news Yahoo Finance has for a symbol, in the order Yahoo gives it.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance  # type: ignore[import-untyped]

    from equicast_market import MarketDataError
    from equicast_market.config import NEWS_COUNT
    from equicast_market.hosts import remember_image_hosts

    try:
        items = yfinance.Ticker(symbol).get_news(count=NEWS_COUNT) or []
    except Exception as exc:
        raise MarketDataError("could not load the news from Yahoo Finance") from exc
    articles = (_article(item) for item in items if isinstance(item, dict))
    found = [article for article in articles if article is not None]
    remember_image_hosts(article.image for article in found)
    return found
