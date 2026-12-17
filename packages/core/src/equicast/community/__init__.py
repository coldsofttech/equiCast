"""Lists the community adds to, and the links for reporting something missing."""

from __future__ import annotations

from typing import TYPE_CHECKING

from equicast._lazy import lazy

if TYPE_CHECKING:
    from equicast.community._community import CommunityList
    from equicast.community._isin import CommunityIsinList
    from equicast.community._tickers import CommunityTickers, ticker_request_url
    from equicast.community.families._fund import CommunityFundFamilies
    from equicast.community.families._index import CommunityIndexProviders
    from equicast.market._isin import report_url as isin_report_url

__all__ = [
    "CommunityFundFamilies",
    "CommunityIndexProviders",
    "CommunityIsinList",
    "CommunityList",
    "CommunityTickers",
    "isin_report_url",
    "ticker_request_url",
]

_EXPORTS: dict[str, str | tuple[str, str]] = {
    "CommunityFundFamilies": "equicast.community.families._fund",
    "CommunityIndexProviders": "equicast.community.families._index",
    "CommunityIsinList": "equicast.community._isin",
    "CommunityList": "equicast.community._community",
    "CommunityTickers": "equicast.community._tickers",
    "isin_report_url": ("equicast.market._isin", "report_url"),
    "ticker_request_url": "equicast.community._tickers",
}

__getattr__, __dir__ = lazy(__name__, _EXPORTS, __all__)
