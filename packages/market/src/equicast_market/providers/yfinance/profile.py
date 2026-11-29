"""Loads the company profile Yahoo Finance has for an instrument."""

import re
from typing import Any

from equicast_market import CompanyProfile, MarketDataError, Officer
from equicast_market.families.fund import fund_family_website
from equicast_market.families.index import index_provider_website
from equicast_market.values import number, text


def _address(info: dict[str, Any]) -> str:
    """Join the mailing address parts, e.g. ``One Apple Park Way, Cupertino, CA 95014``."""
    state_zip = " ".join(part for part in (text(info.get("state")), text(info.get("zip"))) if part)
    parts = [text(info.get("address1")), text(info.get("address2")), text(info.get("city"))]
    return ", ".join(part for part in [*parts, state_zip] if part)


def _first_trade_date(info: dict[str, Any]) -> str:
    """Return the first day Yahoo has trading data for, as an ISO date; this is not a true IPO."""
    from datetime import UTC, datetime

    millis = number(info.get("firstTradeDateMilliseconds"))
    seconds = number(info.get("firstTradeDateEpochUtc"))
    stamp = millis / 1000 if millis is not None else seconds
    if stamp is None:
        return ""
    return datetime.fromtimestamp(stamp, tz=UTC).date().isoformat()


def _ceos(info: dict[str, Any]) -> tuple[Officer, ...]:
    """Return the officers whose title says CEO, with the title as Yahoo reports it."""
    for key in ("companyOfficers", "executiveTeam"):
        found = tuple(
            Officer(name=text(person.get("name")), role=text(person.get("title")))
            for person in info.get(key) or []
            if isinstance(person, dict)
            and text(person.get("name"))
            and re.search(r"\bCEO\b|chief executive", text(person.get("title")), re.IGNORECASE)
        )
        if found:
            return found
    return ()


def load_profile(symbol: str) -> CompanyProfile | None:
    """Return the company profile Yahoo Finance has for a symbol, or ``None`` if none.

    Raises:
        MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
    """
    import yfinance

    try:
        info: dict[str, Any] = yfinance.Ticker(symbol).info or {}
    except Exception as exc:
        raise MarketDataError("could not load the company profile from Yahoo Finance") from exc
    if not info.get("quoteType"):
        return None
    employees = number(info.get("fullTimeEmployees"))
    return CompanyProfile(
        description=text(info.get("longBusinessSummary")),
        sector=text(info.get("sector")),
        industry=text(info.get("industry")),
        website=text(info.get("website"))
        or fund_family_website(
            text(info.get("fundFamily")), text(info.get("longName")), text(info.get("shortName"))
        )
        or index_provider_website(info),
        address=_address(info),
        country=text(info.get("country")),
        region=text(info.get("region")),
        employees=int(employees) if employees is not None else None,
        first_trade_date=_first_trade_date(info),
        ceos=_ceos(info),
    )
