from equicast.screener import Scope, ScopeRule, ScreenerStore, ScreenFilter

from .conftest import STOCK_QUOTES, STOCKS, make_sync

TECH = Scope(rules=(ScopeRule("sector", ("Technology",)),))


def _symbols(store: ScreenerStore, scope: Scope) -> set[str]:
    return {row.symbol for row in store.query(ScreenFilter(scope=scope)).rows}


def test_a_refresh_looks_up_only_the_scope_and_the_store_reports_it(store: ScreenerStore) -> None:
    looked_up: list[str] = []

    def website(symbol: str) -> str:
        looked_up.append(symbol)
        return f"https://{symbol.lower()}.example"

    sync = make_sync(store, STOCKS, STOCK_QUOTES, website=website, scope=lambda: TECH)

    assert sync.run() is True

    assert sorted(looked_up) == ["BIG", "MID"]
    assert _symbols(store, TECH) == {"BIG", "MID"}
    impact = store.scope_impact(TECH)
    assert (impact.total, impact.in_scope) == (3, 2)
    options = store.scope_options()
    assert options.fields["sector"] == (("Technology", 2), ("Energy", 1))
    assert options.details_ready is True


def test_a_limit_keeps_the_largest_and_any_named_ticker(store: ScreenerStore) -> None:
    make_sync(store, STOCKS, STOCK_QUOTES).run()
    rules = (ScopeRule("type", ("EQUITY",)),)

    assert _symbols(store, Scope(rules=rules, limit=1)) == {"BIG"}
    named = (*rules, ScopeRule("tickers", ("mid",)))
    assert _symbols(store, Scope(rules=named, limit=1)) == {"BIG", "MID"}


def test_a_scope_that_matches_nothing_does_not_empty_the_screen(store: ScreenerStore) -> None:
    make_sync(store, STOCKS, STOCK_QUOTES).run()
    nothing = Scope(rules=(ScopeRule("sector", ("Utilities",)),))

    assert _symbols(store, nothing) == {"BIG", "MID", "OIL"}
