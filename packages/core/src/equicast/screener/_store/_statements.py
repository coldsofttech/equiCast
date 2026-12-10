"""The pieces the store builds its queries from."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Any

    from sqlalchemy import Delete, Table, Update

    from equicast.screener._models import ScreenerRow

    # The kinds a website is looked up for: the company's, or the family of a fund.
    WEBSITE_TYPES: tuple[str, ...]
    COLUMNS: tuple[Any, ...]
    SORTS: dict[str, Any]


def __getattr__(name: str) -> Any:
    """Build ``WEBSITE_TYPES``, ``COLUMNS`` and ``SORTS`` on first use, as they need the tables."""
    if name not in ("WEBSITE_TYPES", "COLUMNS", "SORTS"):
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from equicast.screener._config import _settings
    from equicast.screener._db._models import _InstrumentTable as Instrument

    values: dict[str, Any] = {
        "WEBSITE_TYPES": tuple(_settings()["profile"]["website_types"]),
        "COLUMNS": (
            Instrument.symbol,
            Instrument.name,
            Instrument.type,
            Instrument.exchange,
            Instrument.region,
            Instrument.currency,
            Instrument.price,
            Instrument.change_percent,
            Instrument.market_cap_usd,
            Instrument.pe_ratio,
            Instrument.dividend_yield,
            Instrument.cagr,
            Instrument.avg_volume,
            Instrument.volatility,
            Instrument.expiry,
            Instrument.website,
            Instrument.chart,
        ),
        "SORTS": {
            "market_cap": Instrument.market_cap_usd,
            "dividend_yield": Instrument.dividend_yield,
            "price": Instrument.price,
            "change": Instrument.change_percent,
            "cagr": Instrument.cagr,
            "volume": Instrument.avg_volume,
            "volatility": Instrument.volatility,
            "expiry": Instrument.expiry,
            "symbol": Instrument.symbol,
            "name": Instrument.name,
        },
    }
    globals().update(values)
    return values[name]


def _to_row(record: Any) -> ScreenerRow:
    from equicast.screener._models import ScreenerRow
    from equicast.screener._store._chart import _decode_chart

    return ScreenerRow(
        symbol=record.symbol,
        name=record.name,
        instrument_type=record.type,
        exchange=record.exchange,
        region=record.region,
        currency=record.currency,
        price=record.price,
        change_percent=record.change_percent,
        market_cap_usd=record.market_cap_usd,
        pe_ratio=record.pe_ratio,
        dividend_yield=record.dividend_yield,
        cagr=record.cagr,
        avg_volume=record.avg_volume,
        volatility=record.volatility,
        expiry=record.expiry,
        website=record.website,
        trend=_decode_chart(record.chart),
    )


def _like_pattern(text: str) -> str:
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _update_instruments() -> Update:
    """Return an UPDATE of the instruments' table, so the ORM's bulk-by-key mode stays out."""
    from typing import cast

    from sqlalchemy import update

    from equicast.screener._db._models import _InstrumentTable as Instrument

    return update(cast("Table", Instrument.__table__))


def _delete_instruments() -> Delete:
    from typing import cast

    from sqlalchemy import delete

    from equicast.screener._db._models import _InstrumentTable as Instrument

    return delete(cast("Table", Instrument.__table__))


def _listing_wins(given: Any, current: Any) -> Any:
    """Take the listing's value while the vendor has not named the row and the listing has one."""
    from sqlalchemy import and_, case

    from equicast.screener._db._models import _InstrumentTable as Instrument

    return case((and_(Instrument.identity_at.is_(None), given != ""), given), else_=current)
