"""Market search, quotes, history, news, events, ISINs and ticker mapping."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast_market import (
        CompanyProfile,
        Dividend,
        EarningsEvent,
        Fundamentals,
        FundFacts,
        Instrument,
        InstrumentDetails,
        IntradayBar,
        IntradaySeries,
        MarketDataProvider,
        MarketEvent,
        NewsArticle,
        Officer,
        PriceBar,
        Quote,
        RatingEvent,
        Snapshot,
        SplitEvent,
        domain_of,
    )
    from equicast_market.images import fetch_news_image
    from equicast_market.providers import Provider, create_provider

    from equicast._isin import IsinSource, IsinStore, ResolvedIsin, report_url
    from equicast._ticker_mapping import TickerMapper
    from equicast.market._search._search import MarketSearch

__all__ = [
    "CompanyProfile",
    "Dividend",
    "EarningsEvent",
    "FundFacts",
    "Fundamentals",
    "Instrument",
    "InstrumentDetails",
    "IntradayBar",
    "IntradaySeries",
    "IsinSource",
    "IsinStore",
    "MarketDataProvider",
    "MarketEvent",
    "MarketSearch",
    "NewsArticle",
    "Officer",
    "PriceBar",
    "Provider",
    "Quote",
    "RatingEvent",
    "ResolvedIsin",
    "Snapshot",
    "SplitEvent",
    "TickerMapper",
    "create_provider",
    "domain_of",
    "fetch_news_image",
    "report_url",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "CompanyProfile": "equicast_market",
    "Dividend": "equicast_market",
    "EarningsEvent": "equicast_market",
    "FundFacts": "equicast_market",
    "Fundamentals": "equicast_market",
    "Instrument": "equicast_market",
    "InstrumentDetails": "equicast_market",
    "IntradayBar": "equicast_market",
    "IntradaySeries": "equicast_market",
    "IsinSource": "equicast._isin",
    "IsinStore": "equicast._isin",
    "MarketDataProvider": "equicast_market",
    "MarketEvent": "equicast_market",
    "MarketSearch": "equicast.market._search._search",
    "NewsArticle": "equicast_market",
    "Officer": "equicast_market",
    "PriceBar": "equicast_market",
    "Provider": "equicast_market.providers",
    "Quote": "equicast_market",
    "RatingEvent": "equicast_market",
    "ResolvedIsin": "equicast._isin",
    "Snapshot": "equicast_market",
    "SplitEvent": "equicast_market",
    "TickerMapper": "equicast._ticker_mapping",
    "create_provider": "equicast_market.providers",
    "domain_of": "equicast_market",
    "fetch_news_image": "equicast_market.images",
    "report_url": "equicast._isin",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
