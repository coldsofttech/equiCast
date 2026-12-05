import logging
from datetime import UTC, date, datetime
from typing import Any

import pytest

from equicast_market import MarketDataError, PriceBar, RateLimitError
from equicast_market.config import (
    BULK_RETRIES,
    BULK_RETRY_SECONDS,
    CHART_PATH,
    HISTORY_DAYS,
    SUMMARY_PATH,
)
from equicast_market.providers.yfinance.bulk import (
    _at,
    _get,
    load_fund_facts,
    load_recent_history,
    load_website,
)

from .conftest import QUERY1, FakeYfData

pytestmark = pytest.mark.usefixtures("yf_data", "sleeps")


class YFRateLimitError(Exception):
    """Same class name as the one yfinance raises."""


def _summary(**modules: Any) -> dict[str, Any]:
    return {"quoteSummary": {"result": [modules]}}


def _stamp(year: int, month: int, day: int) -> int:
    return int(datetime(year, month, day, 14, tzinfo=UTC).timestamp())


def _chart(
    stamps: list[int],
    close: list[Any],
    *,
    open_: list[Any] | None = None,
    high: list[Any] | None = None,
    low: list[Any] | None = None,
    volume: list[Any] | None = None,
    adjclose: list[Any] | None = None,
) -> dict[str, Any]:
    quote = {"close": close, "open": open_, "high": high, "low": low, "volume": volume}
    indicators: dict[str, Any] = {"quote": [quote]}
    if adjclose is not None:
        indicators["adjclose"] = [{"adjclose": adjclose}]
    return {"chart": {"result": [{"timestamp": stamps, "indicators": indicators}]}}


# --- constants ----------------------------------------------------------------------------------


def test_paths_and_limits() -> None:
    assert SUMMARY_PATH == "/v10/finance/quoteSummary/"
    assert CHART_PATH == "/v8/finance/chart/"
    assert HISTORY_DAYS == 400
    assert BULK_RETRIES == 2


# --- _get ---------------------------------------------------------------------------------------


def test_get_returns_the_body(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [{"a": 1}]
    assert _get("/p/", "AAPL", {"x": 1}) == {"a": 1}


def test_get_builds_the_url_and_passes_params(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [{}]
    _get("/p/", "AAPL", {"x": 1})
    assert yf_data.calls == [(f"{QUERY1}/p/AAPL", {"x": 1})]


@pytest.mark.parametrize(
    ("symbol", "encoded"),
    [
        ("^GSPC", "^GSPC"),
        ("EURUSD=X", "EURUSD=X"),
        ("BRK-B", "BRK-B"),
        ("SAP.DE", "SAP.DE"),
        ("A/B", "A%2FB"),
        ("a b", "a%20b"),
        ("a?b", "a%3Fb"),
    ],
)
def test_get_quotes_the_symbol(yf_data: type[FakeYfData], symbol: str, encoded: str) -> None:
    yf_data.script = [{}]
    _get("/p/", symbol, {})
    assert yf_data.calls[0][0] == f"{QUERY1}/p/{encoded}"


def test_get_returns_none_for_an_unknown_symbol(
    yf_data: type[FakeYfData], sleeps: list[float]
) -> None:
    yf_data.script = [Exception("HTTP Error 404: Not Found")]
    assert _get("/p/", "NOPE", {}) is None
    assert len(yf_data.calls) == 1
    assert sleeps == []


def test_get_raises_a_rate_limit_error_without_retrying(
    yf_data: type[FakeYfData], sleeps: list[float]
) -> None:
    error = YFRateLimitError("Too Many Requests")
    yf_data.script = [error]
    with pytest.raises(RateLimitError) as caught:
        _get("/p/", "AAPL", {})
    assert caught.value.__cause__ is error
    assert len(yf_data.calls) == 1
    assert sleeps == []


@pytest.mark.parametrize("message", ["HTTP 429", "Too Many Requests here"])
def test_get_detects_a_rate_limit_by_message(yf_data: type[FakeYfData], message: str) -> None:
    yf_data.script = [Exception(message)]
    with pytest.raises(RateLimitError):
        _get("/p/", "AAPL", {})


def test_get_retries_then_succeeds(yf_data: type[FakeYfData], sleeps: list[float]) -> None:
    yf_data.script = [OSError("reset"), OSError("reset"), {"ok": True}]
    assert _get("/p/", "AAPL", {}) == {"ok": True}
    assert len(yf_data.calls) == 3
    assert len(sleeps) == 2


def test_get_gives_up_after_the_retries(yf_data: type[FakeYfData], sleeps: list[float]) -> None:
    error = OSError("reset")
    yf_data.script = [error, error, error, {"never": "used"}]
    with pytest.raises(MarketDataError, match="could not load the figures") as caught:
        _get("/p/", "AAPL", {})
    assert caught.value.__cause__ is error
    assert len(yf_data.calls) == BULK_RETRIES + 1
    assert len(sleeps) == BULK_RETRIES


def test_get_pauses_grow_between_tries(
    yf_data: type[FakeYfData], sleeps: list[float], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("random.uniform", lambda low, high: 1.0)
    yf_data.script = [OSError("x"), OSError("x"), OSError("x")]
    with pytest.raises(MarketDataError):
        _get("/p/", "AAPL", {})
    assert sleeps == [BULK_RETRY_SECONDS, BULK_RETRY_SECONDS * 2]


def test_get_pause_is_jittered_between_half_and_full(
    yf_data: type[FakeYfData], sleeps: list[float]
) -> None:
    yf_data.script = [OSError("x"), {}]
    _get("/p/", "AAPL", {})
    assert BULK_RETRY_SECONDS * 0.5 <= sleeps[0] <= BULK_RETRY_SECONDS


def test_get_logs_retries_and_the_final_failure(
    yf_data: type[FakeYfData], caplog: pytest.LogCaptureFixture
) -> None:
    yf_data.script = [OSError("x")] * 3
    with caplog.at_level(logging.WARNING, logger="equicast.market"), pytest.raises(MarketDataError):
        _get("/p/", "AAPL", {})
    levels = [record.levelno for record in caplog.records]
    assert levels == [logging.WARNING, logging.WARNING, logging.ERROR]


# --- load_fund_facts ----------------------------------------------------------------------------


def test_fund_facts_come_from_the_fund_profile_and_statistics(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [
        _summary(
            fundProfile={
                "family": " Vanguard ",
                "categoryName": "Large Blend",
                "feesExpensesInvestment": {"annualReportExpenseRatio": {"raw": 0.0003}},
            },
            defaultKeyStatistics={"fundInceptionDate": {"raw": 974073600}},
        )
    ]
    facts = load_fund_facts("VOO")
    _, params = yf_data.calls[0]
    assert params == {"modules": "fundProfile,defaultKeyStatistics"}
    assert (facts.family, facts.category) == ("Vanguard", "Large Blend")
    assert facts.expense_ratio == 0.03
    assert facts.inception == 974073600


def test_fund_facts_are_empty_for_a_security_that_is_not_a_fund(
    yf_data: type[FakeYfData],
) -> None:
    yf_data.script = [_summary(fundProfile=None, defaultKeyStatistics={})]
    facts = load_fund_facts("AAPL")
    assert (facts.family, facts.category, facts.expense_ratio, facts.inception) == (
        "",
        "",
        None,
        None,
    )


def test_fund_facts_are_empty_when_yahoo_does_not_know_the_symbol(
    yf_data: type[FakeYfData],
) -> None:
    yf_data.script = [{"quoteSummary": {"result": None}}]
    assert load_fund_facts("NOPE").expense_ratio is None


# --- load_website -------------------------------------------------------------------------------


def test_website_comes_from_the_asset_profile(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(assetProfile={"website": "  https://www.apple.com "})]
    assert load_website("AAPL") == "https://www.apple.com"


def test_website_request_asks_for_the_three_modules(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary()]
    load_website("AAPL")
    url, params = yf_data.calls[0]
    assert url == f"{QUERY1}{SUMMARY_PATH}AAPL"
    assert params == {"modules": "assetProfile,fundProfile,quoteType"}


def test_website_falls_back_to_the_fund_family(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(fundProfile={"family": "Vanguard"})]
    assert load_website("VTI") == "https://www.vanguard.com"


def test_website_falls_back_to_the_long_name(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(quoteType={"longName": "iShares Core S&P 500"})]
    assert load_website("IVV") == "https://www.ishares.com"


def test_website_falls_back_to_the_short_name(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(quoteType={"shortName": "Invesco QQQ"})]
    assert load_website("QQQ") == "https://www.invesco.com"


def test_asset_profile_beats_the_fund_family(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [
        _summary(
            assetProfile={"website": "https://own.example"}, fundProfile={"family": "Vanguard"}
        )
    ]
    assert load_website("X") == "https://own.example"


def test_blank_website_falls_back(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(assetProfile={"website": "   "}, fundProfile={"family": "Vanguard"})]
    assert load_website("X") == "https://www.vanguard.com"


@pytest.mark.parametrize(
    "body",
    [
        None,
        {},
        {"quoteSummary": None},
        {"quoteSummary": {}},
        {"quoteSummary": {"result": None}},
        {"quoteSummary": {"result": []}},
    ],
)
def test_website_is_empty_without_a_result(yf_data: type[FakeYfData], body: Any) -> None:
    yf_data.script = [body]
    assert load_website("AAPL") == ""


def test_website_is_empty_when_nothing_matches(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(quoteType={"longName": "Unknown Capital"})]
    assert load_website("X") == ""


def test_website_tolerates_null_modules(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(assetProfile=None, fundProfile=None, quoteType=None)]
    assert load_website("X") == ""


def test_website_is_empty_for_an_unknown_symbol(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [Exception("404")]
    assert load_website("NOPE") == ""


def test_website_errors_propagate(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [YFRateLimitError("429")]
    with pytest.raises(RateLimitError):
        load_website("AAPL")


# --- _at ----------------------------------------------------------------------------------------


def test_at_returns_floats() -> None:
    assert _at([1, 2.5], 0) == 1.0
    assert type(_at([1], 0)) is float
    assert _at([1, 2.5], 1) == 2.5


@pytest.mark.parametrize(
    ("values", "index"),
    [
        (None, 0),
        ("12", 0),
        ((1, 2), 0),
        ({"a": 1}, 0),
        ([1], 1),
        ([1], 5),
        ([None], 0),
        (["1"], 0),
        ([float("nan")], 0),
    ],
)
def test_at_gives_none_for_unusable_input(values: Any, index: int) -> None:
    assert _at(values, index) is None


def test_at_treats_a_boolean_as_a_number() -> None:
    # bool is an int, so it is accepted; documenting the current behaviour.
    assert _at([True], 0) == 1.0


# --- load_recent_history ------------------------------------------------------------------------


def test_history_request_covers_about_a_year(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [{}]
    before = int(datetime.now(UTC).timestamp())
    load_recent_history("AAPL")
    url, params = yf_data.calls[0]
    assert url == f"{QUERY1}{CHART_PATH}AAPL"
    assert params is not None
    assert params["interval"] == "1d"
    assert params["includeAdjustedClose"] == "true"
    assert params["period2"] - before in range(0, 5)
    assert params["period2"] - params["period1"] == HISTORY_DAYS * 86400


def test_history_builds_bars(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [
        _chart(
            [_stamp(2026, 3, 2), _stamp(2026, 3, 3)],
            close=[10.0, 11.0],
            open_=[9.0, 10.0],
            high=[12.0, 13.0],
            low=[8.0, 9.5],
            volume=[100, 200],
            adjclose=[10.0, 11.0],
        )
    ]
    assert load_recent_history("AAPL") == [
        PriceBar(date(2026, 3, 2), 9.0, 12.0, 8.0, 10.0, 100.0),
        PriceBar(date(2026, 3, 3), 10.0, 13.0, 9.5, 11.0, 200.0),
    ]


def test_history_adjusts_every_price_by_the_close_factor(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [
        _chart(
            [_stamp(2026, 3, 2)],
            close=[10.0],
            open_=[8.0],
            high=[12.0],
            low=[6.0],
            volume=[100],
            adjclose=[5.0],
        )
    ]
    [bar] = load_recent_history("AAPL")
    assert (bar.open, bar.high, bar.low, bar.close) == (4.0, 6.0, 3.0, 5.0)
    assert bar.volume == 100.0


def test_history_uses_the_close_when_there_is_no_adjusted_close(
    yf_data: type[FakeYfData],
) -> None:
    yf_data.script = [
        _chart([_stamp(2026, 3, 2)], close=[10.0], open_=[9.0], high=[11.0], low=[8.0])
    ]
    [bar] = load_recent_history("AAPL")
    assert (bar.open, bar.high, bar.low, bar.close) == (9.0, 11.0, 8.0, 10.0)


def test_history_fills_missing_prices_with_the_close(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_chart([_stamp(2026, 3, 2)], close=[10.0], adjclose=[5.0])]
    [bar] = load_recent_history("AAPL")
    assert (bar.open, bar.high, bar.low, bar.close, bar.volume) == (5.0, 5.0, 5.0, 5.0, 0.0)


def test_history_skips_bars_without_a_usable_close(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [
        _chart(
            [_stamp(2026, 3, 2), _stamp(2026, 3, 3), _stamp(2026, 3, 4), _stamp(2026, 3, 5)],
            close=[None, 0.0, -1.0, 4.0],
            adjclose=[1.0, 1.0, 1.0, 4.0],
        )
    ]
    assert [bar.day for bar in load_recent_history("AAPL")] == [date(2026, 3, 5)]


def test_history_skips_bars_without_an_adjusted_close(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [
        _chart([_stamp(2026, 3, 2), _stamp(2026, 3, 3)], close=[4.0, 5.0], adjclose=[None, 5.0])
    ]
    assert [bar.day for bar in load_recent_history("AAPL")] == [date(2026, 3, 3)]


def test_history_skips_nan_closes(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_chart([_stamp(2026, 3, 2)], close=[float("nan")])]
    assert load_recent_history("AAPL") == []


def test_history_ignores_timestamps_beyond_the_values(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_chart([_stamp(2026, 3, 2), _stamp(2026, 3, 3)], close=[4.0])]
    assert len(load_recent_history("AAPL")) == 1


def test_history_uses_the_utc_date(yf_data: type[FakeYfData]) -> None:
    late = int(datetime(2026, 3, 2, 23, 30, tzinfo=UTC).timestamp())
    yf_data.script = [_chart([late], close=[4.0])]
    assert load_recent_history("AAPL")[0].day == date(2026, 3, 2)


def test_history_keeps_vendor_order(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_chart([_stamp(2026, 3, 2), _stamp(2026, 3, 3)], close=[1.0, 2.0])]
    assert [bar.close for bar in load_recent_history("AAPL")] == [1.0, 2.0]


@pytest.mark.parametrize(
    "body",
    [
        None,
        {},
        {"chart": None},
        {"chart": {}},
        {"chart": {"result": None}},
        {"chart": {"result": []}},
        {"chart": {"result": [{}]}},
        {"chart": {"result": [{"timestamp": None, "indicators": None}]}},
    ],
)
def test_history_is_empty_without_data(yf_data: type[FakeYfData], body: Any) -> None:
    yf_data.script = [body]
    assert load_recent_history("AAPL") == []


def test_history_is_empty_for_an_unknown_symbol(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [Exception("404")]
    assert load_recent_history("NOPE") == []


def test_history_errors_propagate(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [OSError("x")] * 3
    with pytest.raises(MarketDataError):
        load_recent_history("AAPL")
