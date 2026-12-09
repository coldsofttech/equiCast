"""The second step of a refresh: each security's website and growth."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence
    from typing import Any

    from sqlalchemy.orm import Session

    from equicast.screener._models import _Lookup


def _lookups_due(
    db: Session, website_before: float, growth_before: float, growth_years: int = 1
) -> list[_Lookup]:
    """Return the securities that need their website, growth, fund facts, or any of them looked up.

    A website is looked up for stocks, ETFs and funds, growth for every kind. A security is
    due when it was never looked up, or last before the matching cutoff; growth is also due
    when it reaches back fewer than ``growth_years`` years. They come by market
    cap, largest first, with those of no known size last.
    """
    from equicast.screener._config import _settings

    facts_types = _settings()["lookup"]["facts_types"]
    from sqlalchemy import and_, or_, select

    from equicast.screener._db._models import _InstrumentTable as Instrument
    from equicast.screener._models import _Lookup
    from equicast.screener._store._statements import WEBSITE_TYPES

    site = and_(
        Instrument.type.in_(WEBSITE_TYPES),
        or_(Instrument.profiled_at.is_(None), Instrument.profiled_at < website_before),
    )
    growth = or_(
        Instrument.cagr_at.is_(None),
        Instrument.chart.is_(None),
        Instrument.cagr_at < growth_before,
        Instrument.cagr_years < growth_years,
    )
    fund = and_(
        Instrument.type.in_(facts_types),
        or_(Instrument.fund_at.is_(None), Instrument.fund_at < website_before),
    )
    statement = (
        select(Instrument.symbol, site, growth, Instrument.market_cap_usd.is_not(None), fund)
        .where(Instrument.price.is_not(None), or_(site, growth, fund))
        .order_by(
            Instrument.market_cap_usd.is_(None),
            Instrument.market_cap_usd.desc(),
            Instrument.symbol,
        )
    )
    return [
        _Lookup(
            symbol=record[0],
            website=bool(record[1]),
            growth=bool(record[2]),
            sized=bool(record[3]),
            fund=bool(record[4]),
        )
        for record in db.execute(statement)
    ]


def _has_pending_lookups(db: Session) -> bool:
    """Return whether a security with figures never had its website or growth looked up."""
    from equicast.screener._config import _settings

    facts_types = _settings()["lookup"]["facts_types"]
    from sqlalchemy import and_, or_, select

    from equicast.screener._db._models import _InstrumentTable as Instrument
    from equicast.screener._store._statements import WEBSITE_TYPES

    statement = (
        select(Instrument.symbol)
        .where(
            Instrument.price.is_not(None),
            or_(
                Instrument.cagr_at.is_(None),
                Instrument.chart.is_(None),
                and_(Instrument.type.in_(WEBSITE_TYPES), Instrument.profiled_at.is_(None)),
                and_(Instrument.type.in_(facts_types), Instrument.fund_at.is_(None)),
            ),
        )
        .limit(1)
    )
    return db.scalar(statement) is not None


def _set_website(db: Session, symbol: str, website: str, now: float) -> None:
    """Note that a security's website was looked up, keeping the stored one if there is none."""
    from equicast.screener._db._models import _InstrumentTable as Instrument
    from equicast.screener._store._statements import _update_instruments

    values: dict[str, Any] = {"profiled_at": now}
    if website:
        values["website"] = website
    db.execute(_update_instruments().where(Instrument.symbol == symbol).values(**values))


def _set_fund_facts(
    db: Session,
    symbol: str,
    family: str,
    category: str,
    expense_ratio: float | None,
    inception: float | None,
    now: float,
    beta: float | None = None,
) -> None:
    """Store what a fund says about itself; a missing figure leaves an empty one, not an old one."""
    from equicast.screener._db._models import _InstrumentTable as Instrument
    from equicast.screener._store._statements import _update_instruments

    db.execute(
        _update_instruments()
        .where(Instrument.symbol == symbol)
        .values(
            fund_family=family,
            fund_category=category,
            expense_ratio=expense_ratio,
            fund_inception=inception,
            beta=beta,
            fund_at=now,
        )
    )


def _set_cagr(
    db: Session,
    symbol: str,
    cagr: float | None,
    now: float,
    trend: Sequence[float] = (),
    years: int = 1,
    volatility: float | None = None,
) -> None:
    """Store a security's growth in percent a year over ``years`` (empty if its history is short).

    The trend is the closes the growth is drawn from, oldest first; none is stored as empty,
    so a security without history is not looked up again just for its trend. ``volatility`` is
    the percent a year over the last year.
    """
    from equicast.screener._db._models import _InstrumentTable as Instrument
    from equicast.screener._store._chart import _encode_chart
    from equicast.screener._store._statements import _update_instruments

    db.execute(
        _update_instruments()
        .where(Instrument.symbol == symbol)
        .values(
            cagr=cagr,
            cagr_at=now,
            cagr_years=years,
            volatility=volatility,
            chart=_encode_chart(trend),
        )
    )


def _shorten_growth(db: Session, years: int) -> None:
    """Cut the growth and chart of securities that reach back more than ``years`` years to it.

    The growth is worked out again from the weekly closes already kept, so nothing is downloaded.
    """
    from sqlalchemy import select

    from equicast.screener._db._models import _InstrumentTable as Instrument
    from equicast.screener._store._chart import _WEEKS_PER_YEAR, _decode_chart, _encode_chart
    from equicast.screener._store._statements import _update_instruments

    rows = db.execute(
        select(Instrument.symbol, Instrument.chart).where(Instrument.cagr_years > years)
    )
    for symbol, data in list(rows):
        closes = _decode_chart(data)[-(years * _WEEKS_PER_YEAR + 1) :]
        rate = None
        if len(closes) > years * _WEEKS_PER_YEAR and closes[0] > 0 and closes[-1] > 0:
            rate = ((closes[-1] / closes[0]) ** (1 / years) - 1) * 100
        db.execute(
            _update_instruments()
            .where(Instrument.symbol == symbol)
            .values(cagr=rate, cagr_years=years, chart=_encode_chart(closes) if data else data)
        )
