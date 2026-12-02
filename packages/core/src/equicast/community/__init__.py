"""Lists the community keeps on GitHub Pages, downloaded and cached by the app."""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.community.community import CommunityList
    from equicast.community.families.fund import CommunityFundFamilies
    from equicast.community.families.index import CommunityIndexProviders
    from equicast.community.isin import CommunityIsinList
    from equicast.community.tickers import CommunityTickers

__all__ = [
    "CommunityFundFamilies",
    "CommunityIndexProviders",
    "CommunityIsinList",
    "CommunityList",
    "CommunityTickers",
]

_LAZY = {
    "CommunityFundFamilies": "equicast.community.families.fund",
    "CommunityIndexProviders": "equicast.community.families.index",
    "CommunityIsinList": "equicast.community.isin",
    "CommunityList": "equicast.community.community",
    "CommunityTickers": "equicast.community.tickers",
}


def __getattr__(name: str) -> Any:
    module = _LAZY.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(__all__)
