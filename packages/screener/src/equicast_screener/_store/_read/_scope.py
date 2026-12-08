"""Which securities are in a scope, and what a scope would cover."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

    from sqlalchemy import ColumnElement
    from sqlalchemy.orm import Session

    from equicast_screener._models import Scope, ScopeImpact, ScopeOptions


"""The types a scope's limit trims; the rest have no market cap to rank by, so they are all kept."""


def _columns() -> dict[str, Any]:
    from equicast_screener._db._models import _InstrumentTable as Instrument

    return {
        "type": Instrument.type,
        "region": Instrument.region,
        "exchange": Instrument.exchange,
        "sector": Instrument.sector,
        "industry": Instrument.industry,
        "tickers": Instrument.symbol,
    }


def _scope_condition(scope: Scope, *, ready_only: bool = False) -> ColumnElement[bool] | None:
    """Return a condition that is true for the securities in scope, or ``None`` for every one.

    The rules match with OR. With a limit, only that many stocks, ETFs and funds are kept, the
    largest by market cap; indexes, currencies, futures and crypto are never trimmed by it. The
    symbols a ``tickers`` rule names are added whatever their size.
    ``ready_only`` leaves out securities that have no figures yet.
    """
    from equicast_screener._config import _settings

    limited = _settings()["scope"]["limited_types"]
    from sqlalchemy import false, or_, select

    from equicast_screener._db._models import _InstrumentTable as Instrument

    if scope.everything:
        return None
    columns = _columns()
    ready = [Instrument.price.is_not(None)] if ready_only else []
    parts: list[ColumnElement[bool]] = []
    sized = [
        columns[rule.field].in_(rule.values)
        for rule in scope.rules
        if rule.field != "tickers" and rule.values
    ]
    if sized and scope.limit is None:
        parts.append(Instrument.symbol.in_(select(Instrument.symbol).where(*ready, or_(*sized))))
    elif sized:
        largest = (
            select(Instrument.symbol)
            .where(*ready, or_(*sized), Instrument.type.in_(limited))
            .order_by(
                Instrument.market_cap_usd.is_(None),
                Instrument.market_cap_usd.desc(),
                Instrument.symbol,
            )
            .limit(scope.limit)
        )
        unsized = select(Instrument.symbol).where(
            *ready, or_(*sized), Instrument.type.not_in(limited)
        )
        parts.append(Instrument.symbol.in_(largest))
        parts.append(Instrument.symbol.in_(unsized))
    named = [
        symbol.upper() for rule in scope.rules if rule.field == "tickers" for symbol in rule.values
    ]
    if named:
        found = select(Instrument.symbol).where(*ready, Instrument.symbol.in_(named))
        parts.append(Instrument.symbol.in_(found))
    return or_(*parts) if parts else false()


def _scope_symbols(db: Session, scope: Scope, *, ready_only: bool = False) -> set[str] | None:
    """Return the symbols in scope, or ``None`` when every security is.

    See ``scope_condition`` for how the rules and the limit apply.
    """
    from sqlalchemy import select

    from equicast_screener._db._models import _InstrumentTable as Instrument

    condition = _scope_condition(scope, ready_only=ready_only)
    if condition is None:
        return None
    return set(db.scalars(select(Instrument.symbol).where(condition)))


def _impact(db: Session, scope: Scope) -> ScopeImpact:
    """Return how many securities there are, how many the scope covers, and how many of those
    still wait for their first lookup."""
    from sqlalchemy import func, or_, select

    from equicast_screener._db._models import _InstrumentTable as Instrument
    from equicast_screener._models import ScopeImpact

    total = int(db.scalar(select(func.count()).select_from(Instrument)) or 0)
    wanted = _scope_symbols(db, scope)
    waiting = set(
        db.scalars(
            select(Instrument.symbol).where(
                or_(
                    Instrument.cagr_at.is_(None),
                    Instrument.cagr_years < scope.growth_years,
                )
            )
        )
    )
    if wanted is None:
        return ScopeImpact(total=total, in_scope=total, to_download=len(waiting))
    return ScopeImpact(total=total, in_scope=len(wanted), to_download=len(wanted & waiting))


def _options(db: Session) -> ScopeOptions:
    """Return each rule field's values with how many securities have them, largest first."""
    from sqlalchemy import func, select

    from equicast_screener._db._models import _InstrumentTable as Instrument
    from equicast_screener._models import ScopeOptions

    fields: dict[str, tuple[tuple[str, int], ...]] = {}
    for name, column in _columns().items():
        if name == "tickers":
            continue
        rows = db.execute(
            select(column, func.count())
            .where(column != "")
            .group_by(column)
            .order_by(func.count().desc(), column)
        )
        fields[name] = tuple((str(value), int(count)) for value, count in rows)
    total = int(db.scalar(select(func.count()).select_from(Instrument)) or 0)
    return ScopeOptions(total=total, fields=fields, details_ready=bool(fields["sector"]))


def _regions(db: Session) -> set[str]:
    """Return the regions the stored securities are in."""
    from sqlalchemy import select

    from equicast_screener._db._models import _InstrumentTable as Instrument

    return {str(region) for region in db.scalars(select(Instrument.region).distinct()) if region}


def _growth_count(db: Session) -> int:
    """Return how many securities have their one-year growth."""
    from sqlalchemy import func, select

    from equicast_screener._db._models import _InstrumentTable as Instrument

    return int(db.scalar(select(func.count(Instrument.cagr))) or 0)
