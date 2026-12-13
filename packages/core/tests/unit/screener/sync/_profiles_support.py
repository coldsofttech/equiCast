import threading
from collections.abc import Callable
from datetime import date, timedelta

from equicast.market import FundFacts, PriceBar
from equicast.screener import ScreenerStore, ScreenFilter
from equicast.screener._models import Scope, ScreenerRow
from equicast.screener._sync._pause import _RateLimitPause
from equicast.screener._sync._profiles import _look_up_details

from .conftest import Clock

TODAY = date(2026, 11, 27)


def _bars() -> list[PriceBar]:
    """Two years of daily closes that rise, so the one-year growth is positive."""
    days = [TODAY - timedelta(days=n) for n in range(800, -1, -1)]
    return [PriceBar(day, c, c, c, c, 1.0) for c, day in enumerate(days, start=100)]


def _growth(bars: list[PriceBar], years: int) -> tuple[float | None, float | None]:
    """Stand-in for the growth core passes in: growth over the history and a fixed volatility."""
    return bars[-1].close / bars[0].close - 1, 0.2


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
    growth: Callable[..., tuple[float | None, float | None]] | None = _growth,
    scope: Scope | None = None,
    force: bool = False,
) -> bool:
    stop = stop or threading.Event()
    return _look_up_details(
        store=store,
        website=website,
        history=history,
        fund_facts=fund_facts,
        growth=growth,
        clock=clock,
        stop=stop,
        pause=_RateLimitPause(stop, clock),
        workers=0,
        begin=recorder.begin,
        advance=recorder.advance,
        scope=scope,
        force=force,
    )


def _row(store: ScreenerStore, symbol: str) -> ScreenerRow:
    return next(r for r in store.query(ScreenFilter(text=symbol)).rows if r.symbol == symbol)
