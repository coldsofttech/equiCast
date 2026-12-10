from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING

import pytest

from equicast import Valuer
from equicast._db import AccountRepository, Database, HoldingRepository, PieRepository
from equicast.goals._store._store import _GoalStore

if TYPE_CHECKING:
    from collections.abc import Callable

#: Prices per symbol in GBP, apart from ``USD`` which is quoted in dollars.
PRICES = {"AAA": (10.0, "GBP"), "BBB": (5.0, "GBP"), "USD": (10.0, "USD"), "USDGBP=X": (0.5, "GBP")}


@pytest.fixture
def prices() -> dict[str, tuple[float, str]]:
    return dict(PRICES)


@pytest.fixture
def money(tmp_path: Path) -> SimpleNamespace:
    """An account holding 100 of AAA (1,000) with a pie holding nothing yet."""
    database = Database(tmp_path / "test.db")
    accounts = AccountRepository(database)
    holdings = HoldingRepository(database)
    pies = PieRepository(database)
    account = accounts.add(1, "ISA", "ISA", "", "", None)
    holdings.add(account.id, "AAA", "A", "LSE", "EQUITY", "", 100, 8)
    pie = pies.add(account.id, "Growth", "", None)
    return SimpleNamespace(
        database=database,
        accounts=accounts,
        holdings=holdings,
        pies=pies,
        account=account.id,
        pie=pie.id,
        store=_GoalStore(database),
    )


@pytest.fixture
def valuer(prices: dict[str, tuple[float, str]]) -> Callable[[], Valuer]:
    return lambda: Valuer(prices.get, "GBP")
