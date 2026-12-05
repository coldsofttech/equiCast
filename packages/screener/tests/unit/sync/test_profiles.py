import threading
from collections.abc import Callable
from datetime import date, timedelta

import pytest
from equicast_market import FundFacts, MarketDataError, PriceBar, Snapshot

from equicast_screener import ScreenerStore, ScreenFilter
from equicast_screener.models import Listing, Scope, ScopeRule, ScreenerRow
from equicast_screener.sync.pause import RateLimitPause
from equicast_screener.sync.profiles import look_up_details
from equicast_screener.sync.settings import MAX_LOOKUP_FAILURES

from .conftest import Clock, stock

TODAY = date(2026, 11, 27)


def _bars() -> list[PriceBar]:
    """Two years of daily closes that rise, so the one-year growth is positive."""
    days = [TODAY - timedelta(days=n) for n in range(800, -1, -1)]
    return [PriceBar(day, c, c, c, c, 1.0) for c, day in enumerate(days, start=100)]


class Recorder:
    def __init__(self) -> None:
        self.total = self.done = 0
        self.advanced = 0
        self.begun = 0

    def begin(self, total: int, done: int) -> None:
        self.begun += 1
        self.total, self.done = total, done

    def advance(self) -> None:
        self.advanced += 1


def _run(
    store: ScreenerStore,
    clock: Clock,
    recorder: Recorder,
    *,
    website: Callable[[str], str] | None = None,
    history: Callable[[str, int], list[PriceBar]] | None = None,
    fund_facts: Callable[[str], FundFacts] | None = None,
    stop: threading.Event | None = None,
    scope: Scope | None = None,
    force: bool = False,
) -> bool:
    stop = stop or threading.Event()
    return look_up_details(
        store=store,
        website=website,
        history=history,
        fund_facts=fund_facts,
        clock=clock,
        stop=stop,
        pause=RateLimitPause(stop, clock),
        workers=0,
        begin=recorder.begin,
        advance=recorder.advance,
        scope=scope,
        force=force,
    )


def _row(store: ScreenerStore, symbol: str) -> ScreenerRow:
    return next(r for r in store.query(ScreenFilter(text=symbol)).rows if r.symbol == symbol)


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
    store.sync_listings([Listing("VOO", "Vanguard S&P 500", "ETF", "PCX", "us", "USD")])
    store.apply(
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
    store.set_website("AAPL", "https://a.example", clock())
    store.set_cagr("AAPL", 1.0, clock(), [1.0])
    store.set_fund_facts("AAPL", "", "", None, None, clock())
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


def test_a_stopped_refresh_ends_the_step_unfinished(store: ScreenerStore, clock: Clock) -> None:
    stock(store, "AAPL")
    stop = threading.Event()
    stop.set()

    assert _run(store, clock, Recorder(), website=lambda s: "x", stop=stop) is False
    assert _row(store, "AAPL").website == ""


def test_a_failed_lookup_is_skipped_and_the_rest_carry_on(
    store: ScreenerStore, clock: Clock
) -> None:
    stock(store, "AAPL", "MSFT")
    recorder = Recorder()

    def website(symbol: str) -> str:
        if symbol == "AAPL":
            raise MarketDataError("offline")
        return "https://m.example"

    finished = _run(store, clock, recorder, website=website)

    assert finished is True
    assert _row(store, "AAPL").website == ""
    assert _row(store, "MSFT").website == "https://m.example"
    assert recorder.advanced == 2


def test_the_step_ends_early_after_too_many_failures_in_a_row(
    store: ScreenerStore, clock: Clock
) -> None:
    symbols = [f"S{n:03d}" for n in range(MAX_LOOKUP_FAILURES + 5)]
    stock(store, *symbols)
    calls: list[str] = []

    def website(symbol: str) -> str:
        calls.append(symbol)
        raise MarketDataError("offline")

    finished = _run(store, clock, Recorder(), website=website)

    assert finished is True
    assert len(calls) == MAX_LOOKUP_FAILURES


def test_a_success_ends_the_run_of_failures(store: ScreenerStore, clock: Clock) -> None:
    symbols = [f"S{n:03d}" for n in range(MAX_LOOKUP_FAILURES + 5)]
    stock(store, *symbols)
    calls: list[str] = []

    def website(symbol: str) -> str:
        calls.append(symbol)
        if len(calls) % 2 == 0:
            return "https://ok.example"
        raise MarketDataError("flaky")

    _run(store, clock, Recorder(), website=website)

    assert len(calls) == len(symbols)


@pytest.mark.parametrize("workers", [0, 2])
def test_lookups_can_run_on_several_threads(
    store: ScreenerStore, clock: Clock, workers: int
) -> None:
    stock(store, "AAPL", "MSFT", "NVDA")
    stop = threading.Event()

    finished = look_up_details(
        store=store,
        website=lambda symbol: f"https://{symbol.lower()}.example",
        history=None,
        clock=clock,
        stop=stop,
        pause=RateLimitPause(stop, clock),
        workers=workers,
        begin=lambda total, done: None,
        advance=lambda: None,
    )

    assert finished is True
    assert {_row(store, s).website for s in ("AAPL", "MSFT", "NVDA")} == {
        "https://aapl.example",
        "https://msft.example",
        "https://nvda.example",
    }
