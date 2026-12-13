"""Tests for the instrument details and profile models."""

import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import (
    InstrumentDetailsResponse,
    OfficerResponse,
    ProfileResponse,
)


def test_details_need_only_a_symbol() -> None:
    assert InstrumentDetailsResponse(symbol="AAPL").model_dump() == {
        "symbol": "AAPL",
        "name": "",
        "exchange": "",
        "quote_type": "",
        "isin": "",
        "tax_domicile": "",
        "website": "",
        "icon_url": None,
    }


@pytest.mark.parametrize(
    ("field", "limit"),
    [
        ("symbol", 20),
        ("name", 200),
        ("exchange", 50),
        ("quote_type", 50),
        ("isin", 12),
        ("tax_domicile", 2),
        ("website", 253),
    ],
)
def test_details_are_limited(field: str, limit: int) -> None:
    InstrumentDetailsResponse(**{"symbol": "S", field: "x" * limit})
    with pytest.raises(ValidationError):
        InstrumentDetailsResponse(**{"symbol": "S", field: "x" * (limit + 1)})


def test_an_officer_needs_a_name_and_a_role() -> None:
    assert OfficerResponse(name="Tim Cook", role="CEO").model_dump() == {
        "name": "Tim Cook",
        "role": "CEO",
    }
    with pytest.raises(ValidationError):
        OfficerResponse(name="Tim Cook")  # type: ignore[call-arg]


def test_an_empty_profile() -> None:
    body = ProfileResponse()
    assert body.model_dump() == {
        "description": "",
        "sector": "",
        "industry": "",
        "website": "",
        "address": "",
        "country": "",
        "region": "",
        "employees": None,
        "first_trade_date": "",
        "ceos": [],
    }


@pytest.mark.parametrize(
    ("field", "limit"),
    [
        ("description", 10_000),
        ("sector", 100),
        ("industry", 100),
        ("website", 253),
        ("address", 300),
        ("country", 100),
        ("region", 100),
        ("first_trade_date", 10),
    ],
)
def test_a_profile_is_limited(field: str, limit: int) -> None:
    ProfileResponse(**{field: "x" * limit})  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        ProfileResponse(**{field: "x" * (limit + 1)})  # type: ignore[arg-type]


def test_the_default_officer_list_is_not_shared() -> None:
    first, second = ProfileResponse(), ProfileResponse()
    first.ceos.append(OfficerResponse(name="a", role="b"))
    assert second.ceos == []
