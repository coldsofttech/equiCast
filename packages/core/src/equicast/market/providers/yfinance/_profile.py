"""Loads the company profile Yahoo Finance has for an instrument."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from equicast.market import CompanyProfile, Officer


def _address(info: dict[str, Any]) -> str:
    """Join the mailing address parts, e.g. ``One Apple Park Way, Cupertino, CA 95014``."""
    from equicast.market._values import _text

    state, postcode = _text(info.get("state")), _text(info.get("zip"))
    state_zip = " ".join(part for part in (state, postcode) if part)
    parts = [_text(info.get("address1")), _text(info.get("address2")), _text(info.get("city"))]
    return ", ".join(part for part in [*parts, state_zip] if part)


def _first_trade_date(info: dict[str, Any]) -> str:
    """Return the first day Yahoo has trading data for, as an ISO date; this is not a true IPO."""
    from datetime import UTC, datetime, timedelta

    from equicast.market._values import _number

    millis = _number(info.get("firstTradeDateMilliseconds"))
    seconds = _number(info.get("firstTradeDateEpochUtc"))
    stamp = millis / 1000 if millis is not None else seconds
    if stamp is None:
        return ""
    # Added to the epoch, as Windows cannot convert a time before 1970 directly.
    return (datetime(1970, 1, 1, tzinfo=UTC) + timedelta(seconds=stamp)).date().isoformat()


def _ceos(info: dict[str, Any]) -> tuple[Officer, ...]:
    """Return the officers whose title says CEO, with the title as Yahoo reports it."""
    import re

    from equicast.market import Officer
    from equicast.market._values import _text

    for key in ("companyOfficers", "executiveTeam"):
        found = tuple(
            Officer(name=_text(person.get("name")), role=_text(person.get("title")))
            for person in info.get(key) or []
            if isinstance(person, dict)
            and _text(person.get("name"))
            and re.search(r"\bCEO\b|chief executive", _text(person.get("title")), re.IGNORECASE)
        )
        if found:
            return found
    return ()


def _load_profile(symbol: str) -> CompanyProfile | None:
    """Return the company profile Yahoo Finance has for a symbol, or ``None`` if none.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance  # type: ignore[import-untyped]

    from equicast.errors import MarketDataError
    from equicast.market import CompanyProfile
    from equicast.market._families.fund import fund_family_website
    from equicast.market._families.index import index_provider_website
    from equicast.market._values import _number, _text

    try:
        info: dict[str, Any] = yfinance.Ticker(symbol).info or {}
    except Exception as exc:
        raise MarketDataError("could not load the company profile from Yahoo Finance") from exc
    if not info.get("quoteType"):
        return None
    employees = _number(info.get("fullTimeEmployees"))
    return CompanyProfile(
        description=_text(info.get("longBusinessSummary")),
        sector=_text(info.get("sector")),
        industry=_text(info.get("industry")),
        website=_text(info.get("website"))
        or fund_family_website(
            _text(info.get("fundFamily")), _text(info.get("longName")), _text(info.get("shortName"))
        )
        or index_provider_website(info),
        address=_address(info),
        country=_text(info.get("country")),
        region=_text(info.get("region")),
        employees=int(employees) if employees is not None else None,
        first_trade_date=_first_trade_date(info),
        ceos=_ceos(info),
    )
