"""Fund facts through the whole stack."""

from typing import Any

import pytest

from equicast.errors import RateLimitError
from equicast.market import FundFacts

from .world import World


def test_an_etf_has_its_facts(market: Any) -> None:
    assert market.fund_facts("VTI") == FundFacts(
        family="Vanguard",
        category="Large Blend",
        expense_ratio=0.03,
        inception=990662400.0,
        beta=1.02,
    )


@pytest.mark.parametrize("symbol", ["AAPL", "NOPE"])
def test_a_company_or_unknown_symbol_has_no_facts(market: Any, symbol: str) -> None:
    assert market.fund_facts(symbol) == FundFacts()


def test_fund_facts_are_asked_for_every_time(market: Any, world: World) -> None:
    market.fund_facts("VTI")
    market.fund_facts("VTI")
    assert world.count("summary", "VTI") == 2


def test_a_rate_limit_on_fund_facts_is_reported_as_one(market: Any, world: World) -> None:
    class YFRateLimitError(Exception):
        pass

    def limited(url: str, params: dict[str, Any]) -> Any:
        raise YFRateLimitError("Too Many Requests")

    world.raw_json = limited  # type: ignore[method-assign]
    with pytest.raises(RateLimitError):
        market.fund_facts("VTI")
