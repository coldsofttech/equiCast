from __future__ import annotations

from equicast.screener import Scope, ScopeRule, with_tickers


def test_watched_symbols_are_added_as_a_tickers_rule() -> None:
    region = ScopeRule("region", ("gb",))
    scope = with_tickers(Scope(rules=(region,), limit=10), ["AAPL"])
    assert scope.rules == (region, ScopeRule("tickers", ("AAPL",)))
    assert scope.limit == 10


def test_nothing_is_added_to_a_scope_of_everything_or_without_symbols() -> None:
    assert with_tickers(Scope(everything=True), ["AAPL"]) == Scope(everything=True)
    assert with_tickers(Scope(), []) == Scope()
