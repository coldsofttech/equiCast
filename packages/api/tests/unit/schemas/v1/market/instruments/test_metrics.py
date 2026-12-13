"""Tests for the key figure, growth and pressure models."""

import pytest
from pydantic import ValidationError

from equicast_api._schemas._v1 import (
    CagrResponse,
    PressureResponse,
    RangeResponse,
    StatsResponse,
)


def test_growth_may_be_missing_for_a_window() -> None:
    assert CagrResponse(cagr={"1": 0.1, "10": None}).cagr == {"1": 0.1, "10": None}
    with pytest.raises(ValidationError):
        CagrResponse(cagr={"1": "fast"})  # type: ignore[dict-item]


def test_a_range_needs_a_low_and_a_high() -> None:
    assert RangeResponse(low=1, high=2).model_dump() == {"low": 1.0, "high": 2.0}
    with pytest.raises(ValidationError):
        RangeResponse(low=1)  # type: ignore[call-arg]


def test_stats_are_all_optional() -> None:
    body = StatsResponse()
    assert body.currency == ""
    assert all(
        getattr(body, name) is None for name in StatsResponse.model_fields if name != "currency"
    )


def test_stats_have_the_expected_figures() -> None:
    assert list(StatsResponse.model_fields) == [
        "currency",
        "price",
        "market_cap",
        "pe_ratio",
        "beta",
        "volatility",
        "dividend_yield",
        "dividend_rate",
        "dividend_frequency",
        "payout_ratio",
        "forward_pe",
        "peg_ratio",
        "price_to_book",
        "price_to_sales",
        "ev_to_ebitda",
        "trailing_eps",
        "forward_eps",
        "free_cash_flow_per_share",
        "gross_margin",
        "operating_margin",
        "profit_margin",
        "return_on_equity",
        "return_on_assets",
        "debt_to_equity",
        "sharpe_ratio",
        "max_drawdown",
        "day",
        "year",
        "risk",
    ]


def test_stats_match_the_librarys_figures() -> None:
    from dataclasses import fields

    from equicast.models import InstrumentStats

    figures = [f.name for f in fields(InstrumentStats)]
    assert list(StatsResponse.model_fields) == [*figures, "risk"]  # rated by the API


def test_stats_hold_two_ranges() -> None:
    body = StatsResponse(day=RangeResponse(low=1, high=2), year={"low": 0.5, "high": 3})  # type: ignore[arg-type]
    assert body.year == RangeResponse(low=0.5, high=3)


@pytest.mark.parametrize(("field", "limit"), [("currency", 10), ("dividend_frequency", 20)])
def test_stats_texts_are_limited(field: str, limit: int) -> None:
    StatsResponse(**{field: "x" * limit})  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        StatsResponse(**{field: "x" * (limit + 1)})  # type: ignore[arg-type]


def test_pressure_may_be_empty_but_must_be_given() -> None:
    assert PressureResponse(buyers=None, sellers=None).buyers is None
    assert PressureResponse(buyers=0.6, sellers=0.4).sellers == 0.4
    with pytest.raises(ValidationError):
        PressureResponse()  # type: ignore[call-arg]
