"""A pie's value spread across sectors, and its growth, served under
``/api/v1/users/me/accounts/{account_id}/pies/{pie_id}``."""

from typing import TYPE_CHECKING, Any

from equicast import by_group
from fastapi import APIRouter, HTTPException, status

from equicast_api._routers._v1._ids import AccountId, PieId
from equicast_api._routers._v1._market._common import Market
from equicast_api._routers._v1._users._accounts._sector_allocation import (
    _sector_allocation,
    _weight,
)
from equicast_api._routers._v1._users._accounts._valuation import Valued
from equicast_api._schemas._v1 import (
    AllocationResponse,
    CagrResponse,
    SectorAllocationResponse,
)
from equicast_api._sessions import CurrentSession

if TYPE_CHECKING:
    from equicast import MarketSearch, Session, Valuer, Weight

router = APIRouter(prefix="/users/me/accounts/{account_id}/pies/{pie_id}", tags=["pies"])

ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_404_NOT_FOUND: {"description": "No such account or pie."},
}


def _positions(
    session: Session, account_id: int, pie_id: int, valued: Valuer
) -> dict[str, float | None]:
    """Return what each holding of the pie is worth, ``None`` where it has no price."""
    from equicast import NotFoundError

    try:
        holdings = session.pies.holdings(account_id, pie_id, valued.price)
    except NotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {h.symbol: h.value for h in holdings}


def _values(session: Session, account_id: int, pie_id: int, valued: Valuer) -> dict[str, float]:
    """Return what each priced holding of the pie is worth, in the user's currency."""
    return {s: v for s, v in _positions(session, account_id, pie_id, valued).items() if v}


def _response(weights: list[Weight]) -> AllocationResponse:
    return AllocationResponse(
        total=sum(w.value for w in weights), items=[_weight(w) for w in weights]
    )


@router.get("/sector-allocation", summary="Get a pie's sector allocation", responses=ERRORS)
def get_pie_sector_allocation(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    market: Market,
    valued: Valued,
) -> SectorAllocationResponse:
    """Return the pie's current value spread across sectors.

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
    return _sector_allocation(_positions(session, account_id, pie_id, valued), market)


@router.get("/asset-allocation", summary="Get a pie's asset allocation", responses=ERRORS)
def get_pie_asset_allocation(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    market: Market,
    valued: Valued,
) -> AllocationResponse:
    """Return the pie's current value spread across asset classes (stocks, ETFs, funds and so on).

    A holding the market has no type for counts under `Unknown`.
    """
    from equicast import asset_class

    values = _values(session, account_id, pie_id, valued)
    groups = {symbol: asset_class(_quote_type(market, symbol)) for symbol in values}
    return _response(by_group(values, groups))


@router.get("/market-cap-allocation", summary="Get a pie's market cap allocation", responses=ERRORS)
def get_pie_market_cap_allocation(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    market: Market,
    valued: Valued,
) -> AllocationResponse:
    """Return the pie's current value spread across market cap bands, largest company first.

    A fund counts by its net assets. A holding with no known market cap counts under `Unknown`.
    """
    from equicast import cap_band, cap_bands
    from equicast.errors import MarketDataError

    values = _values(session, account_id, pie_id, valued)
    try:
        snapshots = market.snapshots(list(values))
    except MarketDataError, ValueError:
        snapshots = []
    rates: dict[str, float | None] = {}
    groups: dict[str, str] = {}
    for snapshot in snapshots:
        usd = _usd(market, snapshot.currency or valued.currency, rates)
        cap = snapshot.market_cap
        groups[snapshot.symbol] = cap_band(cap * usd if cap is not None and usd else None)
    return _response(by_group(values, groups, cap_bands()))


@router.get("/cagr", summary="Get a pie's growth", responses=ERRORS)
def get_pie_cagr(
    account_id: AccountId,
    pie_id: PieId,
    session: CurrentSession,
    market: Market,
    valued: Valued,
) -> CagrResponse:
    """Return the compound annual growth rate over the last 1, 2, 3, 5 and 10 years.

    Each holding's own price growth is blended by what it is worth now, so it shows how the
    holdings performed, not when they were bought. A period is `null` unless holdings making up
    at least half of the pie's value have that much history.
    """
    from equicast import weighted_rates
    from equicast.errors import MarketDataError

    values = _values(session, account_id, pie_id, valued)
    rates: dict[str, dict[int, float | None]] = {}
    for symbol in values:
        try:
            rates[symbol] = market.cagr(symbol)
        except MarketDataError, ValueError:
            continue
    blended = weighted_rates(values, rates)
    return CagrResponse(cagr={str(years): rate for years, rate in blended.items()})


def _quote_type(market: MarketSearch, symbol: str) -> str:
    from equicast.errors import MarketDataError

    try:
        details = market.details(symbol)
    except MarketDataError, ValueError:
        return ""
    return details.quote_type if details else ""


def _usd(market: MarketSearch, currency: str, rates: dict[str, float | None]) -> float | None:
    """Return how many US dollars one main unit of the currency buys, or ``None`` if unknown."""
    from equicast.errors import MarketDataError
    from equicast.imports import split_currency

    major = split_currency(currency)[0]
    if major == "USD":
        return 1.0
    if major not in rates:
        try:
            quote = market.quote(f"{major}USD=X")
        except MarketDataError, ValueError:
            quote = None
        rates[major] = quote.price if quote else None
    return rates[major]
