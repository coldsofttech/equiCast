"""Tests for the dividend and event models."""

from datetime import date

import pytest
from pydantic import TypeAdapter, ValidationError

from equicast_api._schemas._v1 import (
    DividendResponse,
    DividendsResponse,
    EarningsEventResponse,
    EventResponse,
    EventsResponse,
    RatingEventResponse,
    SplitEventResponse,
)

DAY = date(2026, 3, 2)


def test_earnings_event_defaults() -> None:
    body = EarningsEventResponse(date=DAY)
    assert body.model_dump() == {
        "type": "earnings",
        "date": DAY,
        "eps_estimate": None,
        "reported_eps": None,
        "surprise_pct": None,
    }


def test_a_rating_event() -> None:
    body = RatingEventResponse(date=DAY, firm="Acme")
    assert body.type == "rating"
    assert (body.action, body.from_grade, body.to_grade, body.price_target_action) == ("",) * 4
    assert (body.prior_price_target, body.current_price_target) == (None, None)
    with pytest.raises(ValidationError):
        RatingEventResponse(date=DAY)  # type: ignore[call-arg]


def test_a_split_event() -> None:
    assert SplitEventResponse(date=DAY, ratio=4).model_dump() == {
        "type": "split",
        "date": DAY,
        "ratio": 4.0,
    }
    with pytest.raises(ValidationError):
        SplitEventResponse(date=DAY)  # type: ignore[call-arg]


@pytest.mark.parametrize("model", [EarningsEventResponse, RatingEventResponse, SplitEventResponse])
def test_each_event_has_a_fixed_type(model: type) -> None:
    with pytest.raises(ValidationError):
        model(date=DAY, type="other", firm="a", ratio=1)


def test_an_event_is_told_apart_by_its_type() -> None:
    adapter = TypeAdapter(EventResponse)
    assert isinstance(
        adapter.validate_python({"type": "split", "date": "2026-03-02", "ratio": 2}),
        SplitEventResponse,
    )
    assert isinstance(
        adapter.validate_python({"type": "rating", "date": "2026-03-02", "firm": "a"}),
        RatingEventResponse,
    )
    assert isinstance(
        adapter.validate_python({"type": "earnings", "date": "2026-03-02"}), EarningsEventResponse
    )
    with pytest.raises(ValidationError):
        adapter.validate_python({"type": "merger", "date": "2026-03-02"})
    with pytest.raises(ValidationError):
        adapter.validate_python({"date": "2026-03-02", "ratio": 2})


def test_the_events_list() -> None:
    body = EventsResponse(events=[{"type": "split", "date": "2026-03-02", "ratio": 2}])  # type: ignore[list-item]
    assert body.events[0].type == "split"


def test_the_rating_texts_are_limited() -> None:
    for field, limit in (
        ("firm", 200),
        ("action", 50),
        ("from_grade", 100),
        ("to_grade", 100),
        ("price_target_action", 50),
    ):
        RatingEventResponse(**{"date": DAY, "firm": "f", field: "x" * limit})  # type: ignore[arg-type]
        with pytest.raises(ValidationError):
            RatingEventResponse(**{"date": DAY, "firm": "f", field: "x" * (limit + 1)})  # type: ignore[arg-type]


def test_a_dividend_without_a_conversion() -> None:
    assert DividendResponse(date=DAY, amount=0.25).model_dump() == {
        "date": DAY,
        "amount": 0.25,
        "currency": None,
        "converted": None,
        "rate": None,
    }


def test_a_converted_dividend() -> None:
    body = DividendResponse(date=DAY, amount=0.25, currency="USD", converted=0.19, rate=0.76)
    assert (body.converted, body.rate) == (0.19, 0.76)


def test_a_dividend_currency_is_a_three_letter_code() -> None:
    DividendResponse(date=DAY, amount=1, currency="USD")
    with pytest.raises(ValidationError):
        DividendResponse(date=DAY, amount=1, currency="USDX")


def test_dividends_hold_a_list() -> None:
    assert DividendsResponse(payments=[]).payments == []
    with pytest.raises(ValidationError):
        DividendsResponse()  # type: ignore[call-arg]


def test_dates_serialize_as_iso_text() -> None:
    assert DividendResponse(date=DAY, amount=1).model_dump_json().count("2026-03-02") == 1
