from datetime import UTC, date, datetime

import pytest
from pydantic import TypeAdapter, ValidationError

from equicast_api.schemas.v1 import (
    CagrResponse,
    DividendResponse,
    DividendsResponse,
    EarningsEventResponse,
    EventResponse,
    EventsResponse,
    HistoryResponse,
    InstrumentDetailsResponse,
    IntradayResponse,
    LiveQuoteResponse,
    MarketStatusResponse,
    NewsArticleResponse,
    NewsResponse,
    OfficerResponse,
    PressureResponse,
    ProfileResponse,
    RangeResponse,
    RatingEventResponse,
    SplitEventResponse,
    StatsResponse,
)

DAY = date(2026, 3, 2)
NOW = datetime(2026, 3, 2, 12, tzinfo=UTC)


# --- details ------------------------------------------------------------------------------------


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


# --- growth, history, intraday ------------------------------------------------------------------


def test_growth_may_be_missing_for_a_window() -> None:
    assert CagrResponse(cagr={"1": 0.1, "10": None}).cagr == {"1": 0.1, "10": None}
    with pytest.raises(ValidationError):
        CagrResponse(cagr={"1": "fast"})  # type: ignore[dict-item]


def test_history_is_parallel_lists() -> None:
    body = HistoryResponse(dates=["2026-03-02"], open=[1], high=[2], low=[0.5], close=[1.5])
    assert body.model_dump() == {
        "dates": ["2026-03-02"],
        "open": [1.0],
        "high": [2.0],
        "low": [0.5],
        "close": [1.5],
    }


def test_history_needs_every_list() -> None:
    with pytest.raises(ValidationError):
        HistoryResponse(dates=[], open=[], high=[], low=[])  # type: ignore[call-arg]


def test_history_does_not_check_the_lists_have_the_same_length() -> None:
    assert HistoryResponse(dates=["a"], open=[], high=[], low=[], close=[]).dates == ["a"]


def test_intraday_session_is_optional() -> None:
    body = IntradayResponse(times=[], open=[], high=[], low=[], close=[])
    assert (body.session_start, body.session_end) == (None, None)
    with_session = IntradayResponse(
        times=[], open=[], high=[], low=[], close=[], session_start=NOW, session_end=NOW
    )
    assert with_session.session_start == NOW


# --- profile ------------------------------------------------------------------------------------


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
    ProfileResponse(**{field: "x" * limit})
    with pytest.raises(ValidationError):
        ProfileResponse(**{field: "x" * (limit + 1)})


def test_the_default_officer_list_is_not_shared() -> None:
    first, second = ProfileResponse(), ProfileResponse()
    first.ceos.append(OfficerResponse(name="a", role="b"))
    assert second.ceos == []


# --- stats --------------------------------------------------------------------------------------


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
    ]


def test_stats_match_the_librarys_figures() -> None:
    from dataclasses import fields

    from equicast.models import InstrumentStats

    assert list(StatsResponse.model_fields) == [f.name for f in fields(InstrumentStats)]


def test_stats_hold_two_ranges() -> None:
    body = StatsResponse(day=RangeResponse(low=1, high=2), year={"low": 0.5, "high": 3})  # type: ignore[arg-type]
    assert body.year == RangeResponse(low=0.5, high=3)


@pytest.mark.parametrize(("field", "limit"), [("currency", 10), ("dividend_frequency", 20)])
def test_stats_texts_are_limited(field: str, limit: int) -> None:
    StatsResponse(**{field: "x" * limit})
    with pytest.raises(ValidationError):
        StatsResponse(**{field: "x" * (limit + 1)})


# --- market status, live price, pressure --------------------------------------------------------


@pytest.mark.parametrize("state", [True, False, None])
def test_the_market_status_may_be_unknown(state: bool | None) -> None:
    assert MarketStatusResponse(open=state).open is state


def test_the_market_status_must_be_given() -> None:
    with pytest.raises(ValidationError):
        MarketStatusResponse()  # type: ignore[call-arg]


def test_a_live_price_must_say_every_part_even_when_empty() -> None:
    body = LiveQuoteResponse(price=None, previous_close=None, change_percent=None, updated=None)
    assert body.currency == ""
    with pytest.raises(ValidationError):
        LiveQuoteResponse(price=1.0)  # type: ignore[call-arg]


def test_a_live_price() -> None:
    body = LiveQuoteResponse(
        price=110, previous_close=100, change_percent=0.1, currency="USD", updated=NOW
    )
    assert (body.price, body.updated) == (110.0, NOW)


def test_pressure_may_be_empty_but_must_be_given() -> None:
    assert PressureResponse(buyers=None, sellers=None).buyers is None
    assert PressureResponse(buyers=0.6, sellers=0.4).sellers == 0.4
    with pytest.raises(ValidationError):
        PressureResponse()  # type: ignore[call-arg]


# --- news ---------------------------------------------------------------------------------------


def test_an_article() -> None:
    body = NewsArticleResponse(title="t", url="https://x.example", published=NOW)
    assert (body.publisher, body.summary, body.image) == ("", "", "")


@pytest.mark.parametrize(
    ("field", "limit"),
    [("title", 500), ("publisher", 200), ("url", 2000), ("summary", 2000), ("image", 2000)],
)
def test_an_article_is_limited(field: str, limit: int) -> None:
    base = {"title": "t", "url": "u", "published": NOW}
    NewsArticleResponse(**{**base, field: "x" * limit})  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        NewsArticleResponse(**{**base, field: "x" * (limit + 1)})  # type: ignore[arg-type]


@pytest.mark.parametrize("missing", ["title", "url", "published"])
def test_an_article_needs_a_title_a_link_and_a_date(missing: str) -> None:
    data = {"title": "t", "url": "u", "published": NOW}
    del data[missing]
    with pytest.raises(ValidationError):
        NewsArticleResponse(**data)  # type: ignore[arg-type]


def test_news_holds_a_list_of_articles() -> None:
    article = NewsArticleResponse(title="t", url="u", published=NOW)
    assert NewsResponse(articles=[article]).articles == [article]
    assert NewsResponse(articles=[]).articles == []


# --- events -------------------------------------------------------------------------------------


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
        RatingEventResponse(**{"date": DAY, "firm": "f", field: "x" * limit})
        with pytest.raises(ValidationError):
            RatingEventResponse(**{"date": DAY, "firm": "f", field: "x" * (limit + 1)})


# --- dividends ----------------------------------------------------------------------------------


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
