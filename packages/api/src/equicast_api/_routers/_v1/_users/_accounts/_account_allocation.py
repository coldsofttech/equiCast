"""An account's value spread across sectors and more, and its growth, served under
``/api/v1/users/me/accounts/{account_id}``.

Every holding counts: those kept straight in the account and those in its pies, a symbol held in
both adding up."""

from typing import TYPE_CHECKING, Any

from equicast import by_group
from fastapi import APIRouter, HTTPException, status

from equicast_api._routers._v1._ids import AccountId
from equicast_api._routers._v1._market._common import Market
from equicast_api._routers._v1._users._accounts._pie_allocation import (
    _quote_type,
    _response,
    _usd,
)
from equicast_api._routers._v1._users._accounts._sector_allocation import _sector_allocation
from equicast_api._routers._v1._users._accounts._valuation import Valued
from equicast_api._schemas._v1 import AllocationResponse, CagrResponse, SectorAllocationResponse
from equicast_api._sessions import CurrentSession

if TYPE_CHECKING:
    from equicast import Session, Valuer

router = APIRouter(prefix="/users/me/accounts/{account_id}", tags=["accounts"])

ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account."},
}


def _account_positions(
    session: Session, account_id: int, valued: Valuer
) -> dict[str, float | None]:
    """Return what each holding of the account is worth, ``None`` where it has no price."""
    from equicast import NotFoundError, UnknownAccountError

    try:
        direct = session.holdings.list(account_id)
        in_pies = [
            item
            for pie in session.pies.list(account_id)
            for item in session.pies.holdings(account_id, pie.id, valued.price)
        ]
    except (UnknownAccountError, NotFoundError) as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    valued.warm([h.ticker for h in direct] + [p.symbol for p in in_pies])
    values: dict[str, float | None] = {}
    positions = [(h.ticker, valued.value(h).value) for h in direct] + [
        (p.symbol, p.value) for p in in_pies
    ]
    for symbol, value in positions:
        key = symbol.upper()
        held = values.get(key)
        values[key] = held if value is None else (held or 0.0) + value
    return values


def _account_values(session: Session, account_id: int, valued: Valuer) -> dict[str, float]:
    """Return what each priced holding of the account is worth, in the user's currency."""
    return {s: v for s, v in _account_positions(session, account_id, valued).items() if v}


@router.get("/sector-allocation", summary="Get an account's sector allocation", responses=ERRORS)
def get_account_sector_allocation(
    account_id: AccountId,
    session: CurrentSession,
    market: Market,
    valued: Valued,
) -> SectorAllocationResponse:
    """Return the account's current value spread across sectors.

    ETFs and mutual funds are spread by what they hold. Sector percentages are of the value
    classified into sectors. Bonds, cash, crypto and commodities are in `buckets`. What cannot be
    classified is listed in `unclassified` with a reason, and `coverage` says how much of the value
    is in each. `sector_concentration` gives the group count and a Well spread, Moderate or
    Concentrated label (guidance only). `rounded_percent` is `percent` rounded to add up to 100.

    Pro, with a licensed add-on: the largest sector, effective number and top-3 share in
    `sector_concentration`, the holdings behind each sector in `contributors`, and the
    `industries` section. Without it `pro_locked` is true and these are `null`.

    `as_of` is when the oldest fund figures used were fetched, and `stale` flags old ones.
    """
    return _sector_allocation(_account_positions(session, account_id, valued), market)


@router.get("/asset-allocation", summary="Get an account's asset allocation", responses=ERRORS)
def get_account_asset_allocation(
    account_id: AccountId,
    session: CurrentSession,
    market: Market,
    valued: Valued,
) -> AllocationResponse:
    """Return the account's current value spread across asset classes (stocks, ETFs and so on).

    A holding the market has no type for counts under `Unknown`.
    """
    from equicast import asset_class

    values = _account_values(session, account_id, valued)
    groups = {symbol: asset_class(_quote_type(market, symbol)) for symbol in values}
    return _response(by_group(values, groups))


@router.get(
    "/market-cap-allocation", summary="Get an account's market cap allocation", responses=ERRORS
)
def get_account_market_cap_allocation(
    account_id: AccountId,
    session: CurrentSession,
    market: Market,
    valued: Valued,
) -> AllocationResponse:
    """Return the account's current value spread across market cap bands, largest company first.

    A fund counts by its net assets. A holding with no known market cap counts under `Unknown`.
    """
    from equicast import cap_band, cap_bands
    from equicast.errors import MarketDataError

    values = _account_values(session, account_id, valued)
    try:
        snapshots = market.snapshots(list(values))
    except MarketDataError, ValueError:
        snapshots = []
    rates: dict[str, float | None] = {}
    groups: dict[str, str] = {}
    for snapshot in snapshots:
        usd = _usd(market, snapshot.currency or valued.currency, rates)
        cap = snapshot.market_cap
        groups[snapshot.symbol.upper()] = cap_band(cap * usd if cap is not None and usd else None)
    return _response(by_group(values, groups, cap_bands()))


@router.get("/cagr", summary="Get an account's growth", responses=ERRORS)
def get_account_cagr(
    account_id: AccountId,
    session: CurrentSession,
    market: Market,
    valued: Valued,
) -> CagrResponse:
    """Return the compound annual growth rate over the last 1, 2, 3, 5 and 10 years.

    Each holding's own price growth is blended by what it is worth now, so it shows how the
    holdings performed, not when they were bought. A period is `null` unless holdings making up
    at least half of the account's value have that much history.
    """
    from equicast import weighted_rates
    from equicast.errors import MarketDataError

    values = _account_values(session, account_id, valued)
    rates: dict[str, dict[int, float | None]] = {}
    for symbol in values:
        try:
            rates[symbol] = market.cagr(symbol)
        except MarketDataError, ValueError:
            continue
    blended = weighted_rates(values, rates)
    return CagrResponse(cagr={str(years): rate for years, rate in blended.items()})
