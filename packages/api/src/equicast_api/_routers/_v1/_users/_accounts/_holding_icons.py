"""The icons of an account's holdings, under ``/api/v1/users/me/accounts/{account_id}``."""

from fastapi import APIRouter

from equicast_api._routers._v1._ids import AccountId
from equicast_api._routers._v1._market._common import icon_url
from equicast_api._routers._v1._users._accounts._account_history import ERRORS
from equicast_api._routers._v1._users._errors import account_errors
from equicast_api._schemas._v1._users._accounts._holding_icons import HoldingIconsResponse
from equicast_api._sessions import CurrentSession

router = APIRouter(prefix="/users/me/accounts/{account_id}", tags=["accounts"])


@router.get(
    "/holding-icons",
    summary="Get the icons of an account's holdings",
    description="Returns the link to each direct holding's company icon, built from the website "
    "kept in the market database, so it answers at once. The image itself is kept the first time "
    "it is opened. A holding whose website is not stored yet is null; it is queued for the "
    "background market update, so a later call finds it.",
    responses=ERRORS,
)
def get_holding_icons(account_id: AccountId, session: CurrentSession) -> HoldingIconsResponse:
    """Return the icon link of each holding whose website is stored."""

    from equicast_api._stored_icons import stored_icon_websites

    with account_errors():
        tickers = [holding.ticker.upper() for holding in session.holdings.list(account_id)]
    websites = stored_icon_websites(tickers)
    links = {
        ticker: icon_url(websites[ticker]) if ticker in websites else None for ticker in tickers
    }
    return HoldingIconsResponse(icons=links)
