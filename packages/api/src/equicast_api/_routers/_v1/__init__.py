"""Version 1 of the API, served under ``/api/v1``."""

from fastapi import APIRouter, Depends

from equicast_api._routers._v1 import (
    _addons,
    _auth,
    _license,
    _logs,
    _market,
    _settings,
    _users,
    _whoami,
)
from equicast_api._routers._v1._users import _goals, _isin, _ticker_mappings, _watchlists
from equicast_api._routers._v1._users._accounts import (
    _account_allocation,
    _account_day,
    _account_history,
    _account_metrics,
    _accounts,
    _accounts_page,
    _accounts_totals,
    _holding_icons,
    _holdings,
    _imports,
    _pie_allocation,
    _pie_history,
    _pie_view,
    _pies,
    _risk,
    _scope_transactions,
    _transactions,
)
from equicast_api._routers._v1._users._accounts._valued_cache import _clear_on_write

router = APIRouter(tags=["v1"], dependencies=[Depends(_clear_on_write)])
router.include_router(_addons.router)
router.include_router(_auth.router)
router.include_router(_users.router)
router.include_router(_settings.router)
router.include_router(_logs.router)
router.include_router(_license.router)
router.include_router(_accounts_page.router)
router.include_router(_accounts_totals.router)
router.include_router(_accounts.router)
router.include_router(_holdings.router)
router.include_router(_holding_icons.router)
router.include_router(_transactions.router)
router.include_router(_scope_transactions.router)
router.include_router(_imports.router)
router.include_router(_isin.router)
router.include_router(_ticker_mappings.router)
router.include_router(_account_day.router)
router.include_router(_account_history.router)
router.include_router(_account_metrics.router)
router.include_router(_account_allocation.router)
router.include_router(_pies.router)
router.include_router(_pie_history.router)
router.include_router(_pie_view.router)
router.include_router(_pie_allocation.router)
router.include_router(_risk.router)
router.include_router(_watchlists.router)
router.include_router(_goals.router)
router.include_router(_market.router, prefix="/users/me")
router.include_router(_market.public_router)
router.include_router(_whoami.router)

__all__ = ["router"]
