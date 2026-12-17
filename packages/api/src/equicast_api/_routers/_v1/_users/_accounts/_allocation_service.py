"""What the account and pie allocation routes share once their values are known."""

from __future__ import annotations

from functools import cache
from typing import TYPE_CHECKING

from equicast_api._routers._v1._users._accounts._allocation_groups import (
    _asset_groups,
    _cap_groups,
    _response,
)
from equicast_api._schemas._v1 import AllocationResponse, CagrResponse

if TYPE_CHECKING:
    from concurrent.futures import ThreadPoolExecutor

    from equicast import MarketSearch


@cache
def _pool() -> ThreadPoolExecutor:
    """Return the workers every growth request shares."""
    from concurrent.futures import ThreadPoolExecutor

    return ThreadPoolExecutor(max_workers=8, thread_name_prefix="cagr")


def asset_allocation(values: dict[str, float]) -> AllocationResponse:
    """Spread ``values`` (symbol to value) across asset classes."""
    from equicast import by_group

    groups, pending = _asset_groups(list(values))
    return _response(by_group(values, groups), pending)


def market_cap_allocation(values: dict[str, float], currency: str) -> AllocationResponse:
    """Spread ``values`` (symbol to value) across market cap bands, largest company first."""
    from equicast import by_group, cap_bands

    groups, pending = _cap_groups(list(values), currency)
    return _response(by_group(values, groups, cap_bands()), pending)


def cagr(values: dict[str, float], market: MarketSearch) -> CagrResponse:
    """Blend each holding's own growth by what it is worth now."""
    from equicast import weighted_rates
    from equicast.errors import MarketDataError

    def rates_of(symbol: str) -> dict[int, float | None] | None:
        try:
            return market.cagr(symbol)
        except MarketDataError, ValueError:
            return None

    # The vendor answers each symbol on its own, so ask for the symbols side by side.
    found = _pool().map(rates_of, list(values))
    rates = {symbol: rate for symbol, rate in zip(values, found, strict=True) if rate is not None}
    blended = weighted_rates(values, rates)
    return CagrResponse(cagr={str(years): rate for years, rate in blended.items()})
