"""Find the securities that meet a screen or a search."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy import ColumnElement
    from sqlalchemy.orm import Session

    from equicast.screener._models import ScreenerPage, ScreenerRow, ScreenFilter

_YEAR = 365.25 * 24 * 3600  # seconds, for a fund's age


def _query(db: Session, criteria: ScreenFilter) -> ScreenerPage:
    """Return a page of the securities with figures that meet the criteria.

    Raises:
        ScreenerInputError: If the type or sort is not one the Screener offers, a range is
            reversed, or the page is out of range.
    """
    import time

    from sqlalchemy import and_, func, or_, select

    from equicast.screener._db._models import _InstrumentTable as Instrument
    from equicast.screener._models import ScreenerPage
    from equicast.screener._store._read._scope import _scope_condition
    from equicast.screener._store._rules._validation import _validate
    from equicast.screener._store._statements import COLUMNS, SORTS, _like_pattern, _to_row

    _validate(criteria)
    where: list[ColumnElement[bool]] = [
        Instrument.type == criteria.instrument_type,
        Instrument.price.is_not(None),
    ]
    if not criteria.include_duplicates:
        where.append(Instrument.is_primary.is_(True))
    if criteria.region:
        where.append(Instrument.region == criteria.region)
    if criteria.exchange:
        where.append(Instrument.exchange == criteria.exchange)
    if criteria.sector:
        where.append(Instrument.sector == criteria.sector)
    if criteria.industry:
        where.append(Instrument.industry == criteria.industry)
    if criteria.symbols:
        where.append(Instrument.symbol.in_(criteria.symbols))
    # Currency codes are three letters, so they need no escaping in a pattern.
    if criteria.base_currency:
        where.append(Instrument.symbol.like(f"{criteria.base_currency}___=X"))
    if criteria.quote_currency:
        where.append(Instrument.symbol.like(f"___{criteria.quote_currency}=X"))
    if criteria.volume_min is not None:
        where.append(Instrument.avg_volume >= criteria.volume_min)
    if criteria.volume_24h_min is not None:
        where.append(Instrument.volume_24h >= criteria.volume_24h_min)
    if criteria.circulating_supply_min is not None:
        where.append(Instrument.circulating_supply >= criteria.circulating_supply_min)
    if criteria.expires_within_days is not None:
        now = time.time()
        where.append(Instrument.expiry >= now)
        where.append(Instrument.expiry <= now + criteria.expires_within_days * 86_400)
    if criteria.open_interest_min is not None:
        where.append(Instrument.open_interest >= criteria.open_interest_min)
    if criteria.text:
        pattern = _like_pattern(criteria.text)
        where.append(
            or_(
                Instrument.symbol.like(pattern, escape="\\"),
                Instrument.name.like(pattern, escape="\\"),
            )
        )
    if criteria.market_cap_min is not None:
        where.append(Instrument.market_cap_usd >= criteria.market_cap_min)
    if criteria.market_cap_max is not None:
        where.append(Instrument.market_cap_usd <= criteria.market_cap_max)
    if criteria.price_min is not None:
        where.append(Instrument.price >= criteria.price_min)
    if criteria.price_max is not None:
        where.append(Instrument.price <= criteria.price_max)
    if criteria.pe_max is not None:
        where.append(and_(Instrument.pe_ratio > 0, Instrument.pe_ratio <= criteria.pe_max))
    if criteria.dividend_yield_min is not None:
        where.append(Instrument.dividend_yield >= criteria.dividend_yield_min)
    if criteria.cagr_min is not None:
        where.append(Instrument.cagr >= criteria.cagr_min)
    if criteria.expense_ratio_max is not None:
        where.append(Instrument.expense_ratio <= criteria.expense_ratio_max)
    if criteria.beta_max is not None:
        where.append(Instrument.beta <= criteria.beta_max)
    if criteria.volatility_max is not None:
        where.append(Instrument.volatility <= criteria.volatility_max)
    if criteria.fund_family:
        where.append(Instrument.fund_family == criteria.fund_family)
    if criteria.fund_category:
        where.append(Instrument.fund_category == criteria.fund_category)
    if criteria.fund_age_min is not None:
        where.append(Instrument.fund_inception <= time.time() - criteria.fund_age_min * _YEAR)
    if criteria.change_min is not None:
        where.append(Instrument.change_percent >= criteria.change_min)
    if criteria.change_max is not None:
        where.append(Instrument.change_percent <= criteria.change_max)
    if criteria.scope is not None:
        in_scope = _scope_condition(criteria.scope, ready_only=True)
        if in_scope is not None and db.scalar(
            select(Instrument.symbol).where(Instrument.price.is_not(None), in_scope).limit(1)
        ):
            where.append(in_scope)
    column = SORTS[criteria.sort]
    total = db.scalar(select(func.count()).select_from(Instrument).where(*where))
    records = db.execute(
        select(*COLUMNS)
        .where(*where)
        .order_by(
            column.is_(None),
            column.asc() if criteria.ascending else column.desc(),
            Instrument.symbol,
        )
        .limit(criteria.size)
        .offset(criteria.offset)
    ).all()
    return ScreenerPage(rows=tuple(_to_row(record) for record in records), total=int(total or 0))


def _search(db: Session, query: str, limit: int) -> list[ScreenerRow]:
    """Return the securities whose symbol or name contains the text, best match first."""
    from sqlalchemy import or_, select

    from equicast.screener._db._models import _InstrumentTable as Instrument
    from equicast.screener._store._statements import COLUMNS, _like_pattern, _to_row

    needle = query.strip()
    if not needle:
        return []
    pattern = _like_pattern(needle)
    records = db.execute(
        select(*COLUMNS)
        .where(
            or_(
                Instrument.symbol.like(pattern, escape="\\"),
                Instrument.name.like(pattern, escape="\\"),
            )
        )
        .order_by(
            (Instrument.symbol.collate("NOCASE") == needle).desc(),
            Instrument.symbol.like(pattern[1:], escape="\\").desc(),
            Instrument.market_cap_usd.is_(None),
            Instrument.market_cap_usd.desc(),
            Instrument.symbol,
        )
        .limit(limit)
    ).all()
    return [_to_row(record) for record in records]
