"""The sync's settings, read from the ``[sync]`` table of market.core.toml."""

from __future__ import annotations

from datetime import timedelta
from typing import Any


def _settings() -> dict[str, Any]:
    from equicast._config import _catalog as catalog

    section: dict[str, Any] = catalog._section("sync", catalog._MARKET)
    return section


def _minor_majors() -> dict[str, str]:
    """Return each minor currency (such as ``GBp``) with the major one it is a fraction of."""
    from equicast._config import _catalog as catalog

    return {k: v["major"] for k, v in catalog._section("minor_currencies", catalog._MARKET).items()}


def _intervals(price_minutes: int | None = None) -> dict[str, timedelta]:
    """Return how long each dataset stays fresh; prices go stale after ``price_minutes``."""
    s = _settings()
    return {
        "price": timedelta(minutes=price_minutes or s["price_fresh_minutes"]),
        "market_state": timedelta(minutes=price_minutes or s["price_fresh_minutes"]),
        "bars_recent": timedelta(days=1),
        "intraday_5m": timedelta(minutes=s["intraday_5m_minutes"]),
        "intraday_1h": timedelta(minutes=s["intraday_1h_minutes"]),
        "bars_full": timedelta(days=s["bars_refetch_days"]),
        "instrument": timedelta(days=s["instrument_days"]),
        "profile": timedelta(days=s["profile_days"]),
        "fund_facts": timedelta(days=s["fund_facts_days"]),
        "fund_holdings": timedelta(days=s["fund_holdings_days"]),
        "icon": timedelta(days=s["icon_days"]),
        "fundamentals": timedelta(days=s["fundamentals_days"]),
        "events": timedelta(hours=s["events_hours"]),
        "dividends": timedelta(days=s["dividends_days"]),
        "news": timedelta(minutes=s["news_minutes"]),
    }
