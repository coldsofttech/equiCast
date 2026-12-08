from equicast_market import FundFacts, Snapshot

from equicast_screener import ScreenerStore, ScreenFilter
from equicast_screener._models import Listing, Scope, ScopeRule

from ._profiles_support import Recorder, _bars, _row, _run
from .conftest import Clock, stock


def test_without_a_source_there_is_nothing_to_do(store: ScreenerStore, clock: Clock) -> None:
    stock(store, "AAPL")
    recorder = Recorder()

    assert _run(store, clock, recorder) is True
    assert recorder.begun == 0


def test_the_website_and_growth_are_looked_up_and_saved(store: ScreenerStore, clock: Clock) -> None:
    stock(store, "AAPL")
    recorder = Recorder()

    finished = _run(
        store,
        clock,
        recorder,
        website=lambda symbol: f"https://{symbol.lower()}.example",
        history=lambda symbol, years: _bars(),
    )

    row = _row(store, "AAPL")
    assert finished is True
    assert row.website == "https://aapl.example"
    assert row.cagr is not None
    assert row.cagr > 0
    assert len(row.trend) > 10


def test_a_funds_own_facts_are_looked_up_for_funds_only(store: ScreenerStore, clock: Clock) -> None:
    stock(store, "AAPL")
    store._sync_listings([Listing("VOO", "Vanguard S&P 500", "ETF", "PCX", "us", "USD")])
    store._apply(
        ["VOO"], [Snapshot("VOO", price=500.0, market_cap=1e12, currency="USD")], {"USD": 1.0}, 1.0
    )
    asked: list[str] = []

    def facts(symbol: str) -> FundFacts:
        asked.append(symbol)
        return FundFacts(
            family="Vanguard", category="Large Blend", expense_ratio=0.03, inception=1e9
        )

    _run(store, clock, Recorder(), fund_facts=facts)

    assert asked == ["VOO"]
    found = store.query(ScreenFilter(instrument_type="ETF", expense_ratio_max=0.05, fund_age_min=5))
    assert [row.symbol for row in found.rows] == ["VOO"]
    assert store.families("ETF") == [("Vanguard", 1)]
    assert store.query(ScreenFilter(instrument_type="ETF", fund_family="iShares")).rows == ()
    assert store.query(ScreenFilter(instrument_type="ETF", expense_ratio_max=0.01)).rows == ()


def test_progress_is_reported(store: ScreenerStore, clock: Clock) -> None:
    stock(store, "AAPL", "MSFT")
    recorder = Recorder()

    _run(store, clock, recorder, website=lambda symbol: "https://x.example")

    assert (recorder.begun, recorder.total, recorder.done) == (1, 2, 0)
    assert recorder.advanced == 2


def test_what_an_earlier_run_did_counts_as_done(store: ScreenerStore, clock: Clock) -> None:
    stock(store, "AAPL", "MSFT")
    store._set_website("AAPL", "https://a.example", clock())
    store._set_cagr("AAPL", 1.0, clock(), [1.0])
    store._set_fund_facts("AAPL", "", "", None, None, clock())
    recorder = Recorder()

    _run(store, clock, recorder, website=lambda symbol: "", history=lambda symbol, years: _bars())

    assert (recorder.total, recorder.done) == (2, 1)


def test_only_the_securities_in_scope_are_looked_up(store: ScreenerStore, clock: Clock) -> None:
    stock(store, "AAPL", "MSFT", "NVDA")
    recorder = Recorder()

    _run(
        store,
        clock,
        recorder,
        history=lambda symbol, years: _bars(),
        scope=Scope(rules=(ScopeRule("tickers", ("MSFT", "NVDA")),)),
    )

    assert _row(store, "AAPL").cagr is None
    assert _row(store, "MSFT").cagr is not None
    assert (recorder.total, recorder.done, recorder.advanced) == (2, 0, 2)


def test_what_is_out_of_scope_keeps_the_figures_of_the_first_step(
    store: ScreenerStore, clock: Clock
) -> None:
    stock(store, "AAPL", "MSFT")

    _run(store, clock, Recorder(), history=lambda symbol, years: _bars(), scope=Scope())

    assert _row(store, "AAPL").price == 10.0
    assert _row(store, "AAPL").cagr is None


def test_everything_in_scope_looks_up_every_security(store: ScreenerStore, clock: Clock) -> None:
    stock(store, "AAPL", "MSFT")

    _run(
        store,
        clock,
        Recorder(),
        history=lambda symbol, years: _bars(),
        scope=Scope(everything=True),
    )

    assert _row(store, "AAPL").cagr is not None
    assert _row(store, "MSFT").cagr is not None


def test_only_what_the_source_gives_is_saved(store: ScreenerStore, clock: Clock) -> None:
    stock(store, "AAPL")

    _run(store, clock, Recorder(), website=lambda symbol: "https://a.example")

    row = _row(store, "AAPL")
    assert row.website == "https://a.example"
    assert row.cagr is None


def test_nothing_is_looked_up_twice_unless_forced(store: ScreenerStore, clock: Clock) -> None:
    stock(store, "AAPL")
    calls: list[str] = []

    def website(symbol: str) -> str:
        calls.append(symbol)
        return "https://a.example"

    _run(store, clock, Recorder(), website=website, history=lambda symbol, years: _bars())
    _run(store, clock, Recorder(), website=website, history=lambda symbol, years: _bars())
    assert calls == ["AAPL"]

    _run(
        store, clock, Recorder(), website=website, history=lambda symbol, years: _bars(), force=True
    )
    assert calls == ["AAPL", "AAPL"]
