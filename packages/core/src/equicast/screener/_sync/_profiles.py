"""The second step of a refresh: each security's website and one-year growth."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Callable

    from equicast.market import FundFacts, PriceBar
    from equicast.screener._models import Scope, _Lookup
    from equicast.screener._store import ScreenerStore
    from equicast.screener._sync._pause import _RateLimitPause


class _Stop(Protocol):
    """Something that says when the step must end, as a ``threading.Event`` does."""

    def is_set(self) -> bool: ...


def _look_up_details(
    *,
    store: ScreenerStore,
    website: Callable[[str], str] | None,
    history: Callable[[str, int], list[PriceBar]] | None,
    clock: Callable[[], float],
    stop: _Stop,
    pause: _RateLimitPause,
    workers: int,
    begin: Callable[[int, int], None],
    advance: Callable[[], None],
    scope: Scope | None = None,
    force: bool = False,
    fund_facts: Callable[[str], FundFacts] | None = None,
    growth: Callable[[list[PriceBar], int], tuple[float | None, float | None]] | None = None,
) -> bool:
    """Look up the website, growth and fund facts of every security that needs them.

    A website is for stocks, ETFs and funds (shown as the company icon), growth for every kind,
    and the cost, family and launch date for ETFs and funds.
    The figures are already saved, so a vendor that stops answering only ends this step; the
    securities left are tried at the next refresh. A few failures in a row are skipped.

    Only the securities in ``scope`` are looked up (all of them without one); the others keep
    the figures of the first step. ``begin(total, done)`` is called once the work is known, and
    ``advance()`` after each security. ``growth(bars, years)`` gives the growth rate and the
    volatility of a history; without it neither is worked out. Return whether the step finished.
    """
    from contextlib import closing

    from equicast.errors import MarketDataError
    from equicast.screener._logs import _logger
    from equicast.screener._sync._fetching import _fetch_each
    from equicast.screener._sync._helpers import _outside_in, _weekly_closes
    from equicast.screener._sync._settings import (
        _DAY,
        CAGR_FRESH_DAYS,
        MAX_LOOKUP_FAILURES,
        PROFILE_FRESH_DAYS,
    )

    if website is None and history is None and fund_facts is None:
        return True
    now = clock()
    website_before = now + 1 if force else now - PROFILE_FRESH_DAYS * _DAY
    growth_before = now + 1 if force else now - CAGR_FRESH_DAYS * _DAY
    wanted = None if scope is None else store.scope_symbols(scope, ready_only=True)
    years = 1 if scope is None else scope.growth_years
    found = store._lookups_due(website_before, growth_before, years)
    if wanted is not None:
        found = [item for item in found if item.symbol in wanted]
    due = _outside_in(found)
    # The count covers every security in scope with figures, so what an earlier run already
    # looked up counts as done and the bar does not start again from zero.
    ready = store._counts()[1] if wanted is None else len(wanted)
    total = max(ready, len(due))
    begin(total, total - len(due))

    def look_up(
        item: _Lookup,
    ) -> tuple[str, float | None, float | None, list[float], FundFacts | None] | MarketDataError:
        try:
            site = ""
            facts = None
            if fund_facts is not None and item.fund:
                find_facts = fund_facts
                facts = pause.retrying(lambda: find_facts(item.symbol), patient=True)
            if website is not None and item.website:
                find_site = website
                site = pause.retrying(lambda: find_site(item.symbol), patient=True)
            rate = None
            volatility = None
            trend: list[float] = []
            if history is not None and item.growth:
                find_bars = history
                bars = pause.retrying(lambda: find_bars(item.symbol, years), patient=True)
                if growth is not None:
                    rate, volatility = growth(bars, years)
                trend = _weekly_closes(bars, years)
        except MarketDataError as exc:
            _logger.warning("skipped %s in phase profiles: %s", item.symbol, exc)
            return exc
        return site, rate, volatility, trend, facts

    def save(
        item: _Lookup,
        site: str,
        rate: float | None,
        volatility: float | None,
        trend: list[float],
        facts: FundFacts | None,
    ) -> None:
        if facts is not None:
            store._set_fund_facts(
                item.symbol,
                facts.family,
                facts.category,
                facts.expense_ratio,
                facts.inception,
                clock(),
                facts.beta,
            )
        if item.website and website is not None:
            store._set_website(item.symbol, site, clock())
        if item.growth and history is not None:
            store._set_cagr(
                item.symbol,
                None if rate is None else rate * 100,
                clock(),
                trend,
                years,
                None if volatility is None else volatility * 100,
            )

    failures = 0
    with closing(_fetch_each(look_up, due, workers)) as results:
        for item, result in results:
            if stop.is_set():
                return False
            if isinstance(result, MarketDataError):
                failures += 1
                if failures >= MAX_LOOKUP_FAILURES:
                    _logger.warning(
                        "lookups ended early after %d failures in a row", MAX_LOOKUP_FAILURES
                    )
                    return True
            else:
                failures = 0
                save(item, *result)
            advance()
    return not stop.is_set()
