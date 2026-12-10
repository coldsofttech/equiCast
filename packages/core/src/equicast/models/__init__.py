"""Every data type: what the stores return and what the other packages hand back."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast._allocation import SectorWeight, Weight
    from equicast._db._ticker_mappings import TickerMappingRow
    from equicast._imports._types import (
        ImportPreview,
        ImportResult,
        LedgerEntry,
        PlannedPosition,
        TradePlan,
    )
    from equicast._isin import ResolvedIsin
    from equicast._ticker_mapping import ImportInstrument
    from equicast._valuation import Valuation
    from equicast.integrations import (
        AveragePriceRow,
        CorporateAction,
        InvalidRow,
        ParseResult,
        TradeRow,
    )
    from equicast.market import (
        CompanyProfile,
        Dividend,
        EarningsEvent,
        Fundamentals,
        FundFacts,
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
        Snapshot,
        SplitEvent,
    )
    from equicast.models._account import Account
    from equicast.models._dividend import DividendPayment
    from equicast.models._holding import Holding
    from equicast.models._instrument_stats import InstrumentStats, PriceRange
    from equicast.models._pie import Pie
    from equicast.models._pie_holding import PieHolding
    from equicast.models._transaction import Transaction, TransactionOriginal, TransactionPage
    from equicast.models._user import User
    from equicast.models._user_profile import UserProfile
    from equicast.models._watchlist import Watchlist, WatchlistItem
    from equicast.models.settings._general import GeneralSettings
    from equicast.models.settings._market import MarketSettings
    from equicast.pies._value_series import Point
    from equicast.screener import (
        Listing,
        Scope,
        ScopeImpact,
        ScopeOptions,
        ScopeRule,
        ScreenerPage,
        ScreenerRow,
        ScreenFilter,
        SyncStatus,
    )

__all__ = [
    "Account",
    "AveragePriceRow",
    "CompanyProfile",
    "CorporateAction",
    "Dividend",
    "DividendPayment",
    "EarningsEvent",
    "FundFacts",
    "Fundamentals",
    "GeneralSettings",
    "Holding",
    "ImportInstrument",
    "ImportPreview",
    "ImportResult",
    "Instrument",
    "InstrumentDetails",
    "InstrumentStats",
    "IntradayBar",
    "IntradaySeries",
    "InvalidRow",
    "LedgerEntry",
    "Listing",
    "MarketEvent",
    "MarketSettings",
    "NewsArticle",
    "Officer",
    "ParseResult",
    "Pie",
    "PieHolding",
    "PlannedPosition",
    "Point",
    "PriceBar",
    "PriceRange",
    "Quote",
    "RatingEvent",
    "ResolvedIsin",
    "Scope",
    "ScopeImpact",
    "ScopeOptions",
    "ScopeRule",
    "ScreenFilter",
    "ScreenerPage",
    "ScreenerRow",
    "SectorWeight",
    "Snapshot",
    "SplitEvent",
    "SyncStatus",
    "TickerMappingRow",
    "TradePlan",
    "TradeRow",
    "Transaction",
    "TransactionOriginal",
    "TransactionPage",
    "User",
    "UserProfile",
    "Valuation",
    "Watchlist",
    "WatchlistItem",
    "Weight",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "Account": "equicast.models._account",
    "AveragePriceRow": "equicast.integrations",
    "CompanyProfile": "equicast.market",
    "CorporateAction": "equicast.integrations",
    "Dividend": "equicast.market",
    "DividendPayment": "equicast.models._dividend",
    "EarningsEvent": "equicast.market",
    "FundFacts": "equicast.market",
    "Fundamentals": "equicast.market",
    "GeneralSettings": "equicast.models.settings._general",
    "Holding": "equicast.models._holding",
    "ImportInstrument": "equicast._ticker_mapping",
    "ImportPreview": "equicast._imports._types",
    "ImportResult": "equicast._imports._types",
    "Instrument": "equicast.market",
    "InstrumentDetails": "equicast.market",
    "InstrumentStats": "equicast.models._instrument_stats",
    "IntradayBar": "equicast.market",
    "IntradaySeries": "equicast.market",
    "InvalidRow": "equicast.integrations",
    "LedgerEntry": "equicast._imports._types",
    "Listing": "equicast.screener",
    "MarketEvent": "equicast.market",
    "MarketSettings": "equicast.models.settings._market",
    "NewsArticle": "equicast.market",
    "Officer": "equicast.market",
    "ParseResult": "equicast.integrations",
    "Pie": "equicast.models._pie",
    "PieHolding": "equicast.models._pie_holding",
    "PlannedPosition": "equicast._imports._types",
    "Point": "equicast.pies._value_series",
    "PriceBar": "equicast.market",
    "PriceRange": "equicast.models._instrument_stats",
    "Quote": "equicast.market",
    "RatingEvent": "equicast.market",
    "ResolvedIsin": "equicast._isin",
    "Scope": "equicast.screener",
    "ScopeImpact": "equicast.screener",
    "ScopeOptions": "equicast.screener",
    "ScopeRule": "equicast.screener",
    "ScreenFilter": "equicast.screener",
    "ScreenerPage": "equicast.screener",
    "ScreenerRow": "equicast.screener",
    "SectorWeight": "equicast._allocation",
    "Snapshot": "equicast.market",
    "SplitEvent": "equicast.market",
    "SyncStatus": "equicast.screener",
    "TickerMappingRow": "equicast._db._ticker_mappings",
    "TradePlan": "equicast._imports._types",
    "TradeRow": "equicast.integrations",
    "Transaction": "equicast.models._transaction",
    "TransactionOriginal": "equicast.models._transaction",
    "TransactionPage": "equicast.models._transaction",
    "User": "equicast.models._user",
    "UserProfile": "equicast.models._user_profile",
    "Valuation": "equicast._valuation",
    "Watchlist": "equicast.models._watchlist",
    "WatchlistItem": "equicast.models._watchlist",
    "Weight": "equicast._allocation",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
