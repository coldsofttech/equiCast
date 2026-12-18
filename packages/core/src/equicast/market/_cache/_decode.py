"""Turning the JSON the market sync stores back into the market models."""

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market._models import Dividend, MarketEvent, NewsArticle, PriceBar


def _bars_of(rows: list[dict[str, Any]]) -> list[PriceBar]:
    """Return stored daily bars, oldest first, as price bars."""
    from equicast.market._models import PriceBar

    return [
        PriceBar(
            date.fromisoformat(r["day"]),
            r["open"],
            r["high"],
            r["low"],
            r["close"],
            r["volume"] or 0.0,
        )
        for r in rows
        if None not in (r["open"], r["high"], r["low"], r["close"])
    ]


def _news_of(items: list[dict[str, Any]]) -> list[NewsArticle]:
    """Return stored news as articles."""
    from equicast.market._models import NewsArticle

    return [
        NewsArticle(**{**i, "published": datetime.fromisoformat(i["published"])}) for i in items
    ]


def _dividends_of(items: list[dict[str, Any]]) -> list[Dividend]:
    """Return stored dividends as dividends."""
    from equicast.market._models import Dividend

    return [Dividend(date.fromisoformat(i["date"]), i["amount"]) for i in items]


def _events_of(items: list[dict[str, Any]]) -> list[MarketEvent]:
    """Return stored events as earnings, rating or split events, told apart by their fields."""
    from equicast.market._models import EarningsEvent, RatingEvent, SplitEvent

    found: list[MarketEvent] = []
    for item in items:
        data = {**item, "date": date.fromisoformat(item["date"])}
        if "ratio" in data:
            found.append(SplitEvent(**data))
        elif "firm" in data:
            found.append(RatingEvent(**data))
        else:
            found.append(EarningsEvent(**data))
    return found


# What each stored dataset of a list is turned back into.
_LISTS: dict[str, Callable[[list[dict[str, Any]]], list[Any]]] = {
    "news": _news_of,
    "dividends": _dividends_of,
    "events": _events_of,
}
