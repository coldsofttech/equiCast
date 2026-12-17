"""Every data type: what the stores return and what the other packages hand back."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy
from equicast.models._exports import _EXPORTS

if TYPE_CHECKING:
    from equicast._db._ticker_mappings import TickerMappingRow
    from equicast.holdings._allocation import SectorWeight, Weight
    from equicast.holdings._valuation import Valuation
    from equicast.imports._ticker_mapping import ImportInstrument
    from equicast.imports._types import (
        ImportPreview,
        ImportResult,
        LedgerEntry,
        PlannedPosition,
        TradePlan,
    )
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
    from equicast.market._isin import ResolvedIsin
    from equicast.models._account import Account
    from equicast.models._dividend import DividendPayment
    from equicast.models._goal import Goal, GoalContribution, GoalProgress, GoalSource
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
    "Goal",
    "GoalContribution",
    "GoalProgress",
    "GoalSource",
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

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
