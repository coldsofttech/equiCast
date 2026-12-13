from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from equicast.screener._db import _ScreenerDatabase
from equicast.screener._db._models import _InstrumentTable
from equicast.screener._store._chart import _encode_chart


def instrument(symbol: str, **values: object) -> _InstrumentTable:
    fields: dict[str, object] = {
        "name": symbol,
        "type": "EQUITY",
        "exchange": "",
        "region": "",
        "sector": "",
        "industry": "",
        "price": 1.0,
        "is_primary": True,
    }
    # A stock has its facts (its beta) looked up too; most tests treat it as done.
    merged = {**fields, **values}
    if merged["type"] == "EQUITY":
        merged.setdefault("fund_at", 1e12)
    return _InstrumentTable(symbol=symbol, **merged)


@pytest.fixture
def session(tmp_path: Path) -> Iterator[Session]:
    with _ScreenerDatabase(tmp_path / "screener.db").session() as db:
        yield db


@pytest.fixture
def market(session: Session) -> Session:
    session.add_all(
        [
            instrument(
                "AAPL",
                name="Apple Inc.",
                exchange="NMS",
                region="US",
                price=200.0,
                change_percent=1.0,
                market_cap_usd=3e12,
                pe_ratio=30.0,
                dividend_yield=0.5,
                cagr=20.0,
                sector="Tech",
                industry="Hardware",
                chart=_encode_chart([1.0, 2.5, 3.0]),
            ),
            instrument(
                "MSFT",
                name="Microsoft",
                exchange="NMS",
                region="US",
                price=400.0,
                change_percent=-2.0,
                market_cap_usd=3.1e12,
                pe_ratio=35.0,
                dividend_yield=0.8,
                cagr=15.0,
                sector="Tech",
                industry="Software",
            ),
            instrument(
                "SAP",
                name="SAP SE",
                exchange="XETRA",
                region="DE",
                price=150.0,
                change_percent=0.5,
                market_cap_usd=2e11,
                pe_ratio=-1.0,
                dividend_yield=1.5,
                cagr=5.0,
                sector="Tech",
                industry="Software",
            ),
            instrument(
                "AAPL.MX",
                name="Apple Inc.",
                exchange="MEX",
                region="MX",
                price=3000.0,
                sector="Tech",
                industry="Hardware",
                is_primary=False,
            ),
            instrument("BLANK", name="Blank"),
            instrument("NOPRICE", name="No Price", exchange="NMS", price=None, sector="Tech"),
            instrument(
                "SPY",
                name="S&P 500 ETF",
                type="ETF",
                exchange="PCX",
                region="US",
                price=500.0,
                market_cap_usd=5e11,
            ),
        ]
    )
    session.commit()
    return session
