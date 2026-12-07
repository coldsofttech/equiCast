"""Fund facts and website loading."""

from typing import Any

import pytest

from equicast_market import RateLimitError
from equicast_market.config._settings import _SUMMARY_PATH
from equicast_market.providers.yfinance._bulk import _load_fund_facts, _load_website

from .bulk_helpers import YFRateLimitError, _summary
from .conftest import QUERY1, FakeYfData

pytestmark = pytest.mark.usefixtures("yf_data", "sleeps")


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
    facts = _load_fund_facts("VOO")
    _, params = yf_data.calls[0]
    assert params == {"modules": "fundProfile,defaultKeyStatistics"}
    assert (facts.family, facts.category) == ("Vanguard", "Large Blend")
    assert facts.expense_ratio == 0.03
    assert facts.inception == 974073600


def test_fund_facts_are_empty_for_a_security_that_is_not_a_fund(
    yf_data: type[FakeYfData],
) -> None:
    yf_data.script = [_summary(fundProfile=None, defaultKeyStatistics={})]
    facts = _load_fund_facts("AAPL")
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
    assert _load_fund_facts("NOPE").expense_ratio is None


def test_website_comes_from_the_asset_profile(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(assetProfile={"website": "  https://www.apple.com "})]
    assert _load_website("AAPL") == "https://www.apple.com"


def test_website_request_asks_for_the_three_modules(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary()]
    _load_website("AAPL")
    url, params = yf_data.calls[0]
    assert url == f"{QUERY1}{_SUMMARY_PATH}AAPL"
    assert params == {"modules": "assetProfile,fundProfile,quoteType"}


def test_website_falls_back_to_the_fund_family(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(fundProfile={"family": "Vanguard"})]
    assert _load_website("VTI") == "https://www.vanguard.com"


def test_website_falls_back_to_the_long_name(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(quoteType={"longName": "iShares Core S&P 500"})]
    assert _load_website("IVV") == "https://www.ishares.com"


def test_website_falls_back_to_the_short_name(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(quoteType={"shortName": "Invesco QQQ"})]
    assert _load_website("QQQ") == "https://www.invesco.com"


def test_asset_profile_beats_the_fund_family(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [
        _summary(
            assetProfile={"website": "https://own.example"}, fundProfile={"family": "Vanguard"}
        )
    ]
    assert _load_website("X") == "https://own.example"


def test_blank_website_falls_back(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(assetProfile={"website": "   "}, fundProfile={"family": "Vanguard"})]
    assert _load_website("X") == "https://www.vanguard.com"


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
    assert _load_website("AAPL") == ""


def test_website_is_empty_when_nothing_matches(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(quoteType={"longName": "Unknown Capital"})]
    assert _load_website("X") == ""


def test_website_tolerates_null_modules(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [_summary(assetProfile=None, fundProfile=None, quoteType=None)]
    assert _load_website("X") == ""


def test_website_is_empty_for_an_unknown_symbol(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [Exception("404")]
    assert _load_website("NOPE") == ""


def test_website_errors_propagate(yf_data: type[FakeYfData]) -> None:
    yf_data.script = [YFRateLimitError("429")]
    with pytest.raises(RateLimitError):
        _load_website("AAPL")
