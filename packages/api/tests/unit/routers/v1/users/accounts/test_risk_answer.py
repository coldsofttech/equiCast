"""Where the risk answer gets each holding's kind and name."""

from types import SimpleNamespace

from equicast.market import Snapshot

from equicast_api._routers._v1._users._accounts._risk_answer import _positions_to_rate


def test_the_kind_and_name_come_from_the_batch_quote_without_a_lookup_per_symbol(market) -> None:  # type: ignore[no-untyped-def]
    market.results["snapshots"] = [
        Snapshot("AAPL", name="Apple Inc.", currency="GBP", quote_type="EQUITY")
    ]
    positions, unconverted = _positions_to_rate({"AAPL": 100.0}, market, "GBP")
    assert [(p.quote_type, p.name) for p in positions] == [("EQUITY", "Apple Inc.")]
    assert market.called("details") == []
    assert len(market.called("snapshots")) == 1
    assert unconverted == set()


def test_a_symbol_the_batch_quote_gives_no_kind_for_is_looked_up_on_its_own(market) -> None:  # type: ignore[no-untyped-def]
    market.results["snapshots"] = [Snapshot("AAPL", name="Apple", currency="GBP")]
    market.results["details"] = SimpleNamespace(quote_type="ETF", name="Apple ETF")
    market.results["lookup_fund_facts"] = SimpleNamespace(category="")
    positions, _ = _positions_to_rate({"AAPL": 100.0}, market, "GBP")
    assert [(p.quote_type, p.name) for p in positions] == [("ETF", "Apple ETF")]
    assert market.called("details") == [("AAPL",)]


def test_a_symbol_missing_from_the_batch_quote_is_looked_up_on_its_own(market) -> None:  # type: ignore[no-untyped-def]
    market.results["snapshots"] = []
    market.results["details"] = SimpleNamespace(quote_type="EQUITY", name="Gone Ltd")
    positions, _ = _positions_to_rate({"GONE": 5.0}, market, "GBP")
    assert [(p.quote_type, p.name) for p in positions] == [("EQUITY", "Gone Ltd")]
