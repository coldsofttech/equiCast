"""Market search, quotes, history, news, events, ISINs and ticker mapping."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast.imports._ticker_mapping import TickerMapper
    from equicast.market._cache import CachedProvider
    from equicast.market._icons import domain_of
    from equicast.market._isin import IsinSource, IsinStore, ResolvedIsin, report_url
    from equicast.market._models import (
        AssetAllocation,
        CompanyProfile,
        Dividend,
        EarningsEvent,
        Fundamentals,
        FundFacts,
        FundHolding,
        FundHoldings,
        Instrument,
        InstrumentDetails,
        IntradayBar,
        IntradaySeries,
        MarketEvent,
        NewsArticle,
        Officer,
        PriceBar,
        Quote,
        RatingEvent,
        SectorWeight,
        Snapshot,
        SplitEvent,
    )
    from equicast.market._provider import MarketDataProvider
    from equicast.market._search._search import MarketSearch
    from equicast.market._settings import CacheTtls
    from equicast.market.images import fetch_news_image
    from equicast.market.providers import Provider, create_provider

__all__ = [
    "AssetAllocation",
    "CacheTtls",
    "CachedProvider",
    "CompanyProfile",
    "Dividend",
    "EarningsEvent",
    "FundFacts",
    "FundHolding",
    "FundHoldings",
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
    "MarketSync",
    "MarketSyncStatus",
    "NewsArticle",
    "Officer",
    "PriceBar",
    "Provider",
    "Quote",
    "RatingEvent",
    "ResolvedIsin",
    "SectorWeight",
    "Snapshot",
    "SplitEvent",
    "TickerMapper",
    "create_provider",
    "domain_of",
    "fetch_news_image",
    "report_url",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "AssetAllocation": "equicast.market._models",
    "FundHolding": "equicast.market._models",
    "FundHoldings": "equicast.market._models",
    "SectorWeight": "equicast.market._models",
    "CacheTtls": "equicast.market._settings",
    "CachedProvider": "equicast.market._cache",
    "CompanyProfile": "equicast.market._models",
    "Dividend": "equicast.market._models",
    "EarningsEvent": "equicast.market._models",
    "FundFacts": "equicast.market._models",
    "Fundamentals": "equicast.market._models",
    "Instrument": "equicast.market._models",
    "InstrumentDetails": "equicast.market._models",
    "IntradayBar": "equicast.market._models",
    "IntradaySeries": "equicast.market._models",
    "IsinSource": "equicast.market._isin",
    "IsinStore": "equicast.market._isin",
    "MarketDataProvider": "equicast.market._provider",
    "MarketEvent": "equicast.market._models",
    "MarketSearch": "equicast.market._search._search",
    "MarketSync": "equicast.market._sync",
    "MarketSyncStatus": "equicast.market._sync",
    "NewsArticle": "equicast.market._models",
    "Officer": "equicast.market._models",
    "PriceBar": "equicast.market._models",
    "Provider": "equicast.market.providers",
    "Quote": "equicast.market._models",
    "RatingEvent": "equicast.market._models",
    "ResolvedIsin": "equicast.market._isin",
    "Snapshot": "equicast.market._models",
    "SplitEvent": "equicast.market._models",
    "TickerMapper": "equicast.imports._ticker_mapping",
    "create_provider": "equicast.market.providers",
    "domain_of": "equicast.market._icons",
    "fetch_news_image": "equicast.market.images",
    "report_url": "equicast.market._isin",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
