"""Gathers each built-in list: which securities it holds, and their figures in its order."""

from dataclasses import dataclass, replace
from enum import StrEnum
from typing import TYPE_CHECKING

from equicast_api._routers._v1._users._watchlists._figures import _figures

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Any

    from equicast.market import MarketSearch
    from equicast.screener import ScreenerStore, ScreenerSync
    from equicast.watchlists import HeldInstrument, WatchlistQuote

    from equicast_api._sessions import CurrentSession

# Instrument types whose figures are not money, so they carry no currency.
_NOT_MONEY = ("INDEX", "CURRENCY")


class BuiltInKey(StrEnum):
    """The built-in lists, in the order they are shown."""

    HOLDINGS = "holdings"
    MARKETS = "markets"
    WINNERS = "winners"
    LOSERS = "losers"
    MOVERS = "movers"
    HIGH = "high"
    LOW = "low"
    YIELD = "yield"
    EX_DIVIDEND = "ex-dividend"


class Period(StrEnum):
    """What a change is measured over."""

    DAY = "day"
    WEEK = "1w"
    MONTH = "1m"
    YEAR = "1y"


@dataclass(frozen=True)
class _Sources:
    session: CurrentSession
    market: MarketSearch
    store: ScreenerStore
    sync: ScreenerSync
    rate_of: Callable[..., Any]

    def figures(self, symbols: list[str], native: bool = False) -> list[WatchlistQuote]:
        return _figures(
            symbols, {}, self.session, self.market, self.store, self.sync, self.rate_of, native
        )


def _built_in(
    key: BuiltInKey, sources: _Sources, period: Period, account_id: int | None
) -> list[WatchlistQuote]:
    from equicast.watchlists import rank_quotes, screener_picks

    if key is BuiltInKey.MARKETS:
        return _markets(sources)
    if key is BuiltInKey.HOLDINGS:
        held = sources.session.watchlists.holdings()
        quotes = _held_figures(sources, held)
        return sorted(quotes, key=lambda quote: (quote.name or quote.symbol).casefold())
    if key is BuiltInKey.MOVERS:
        held = sources.session.watchlists.holdings(account_id)
        return rank_quotes(_held_figures(sources, held), period.value)
    if key is BuiltInKey.EX_DIVIDEND:
        return _going_ex_dividend(sources)
    picks = screener_picks(sources.store, key.value, period.value)
    quotes = sources.figures(picks)
    if key in (BuiltInKey.WINNERS, BuiltInKey.LOSERS):
        return rank_quotes(quotes, period.value, falling=key is BuiltInKey.LOSERS)
    return quotes


def _member_count(key: BuiltInKey, sources: _Sources) -> int:
    """How many securities a list holds, without pricing them."""
    from equicast.watchlists import market_symbols, screener_picks

    if key is BuiltInKey.MARKETS:
        return len(market_symbols())
    if key in (BuiltInKey.HOLDINGS, BuiltInKey.MOVERS):
        return len(sources.session.watchlists.holdings())
    if key is BuiltInKey.EX_DIVIDEND:
        return len(_ex_dividend_dates(sources, sources.session.watchlists.holdings()) or {})
    return len(screener_picks(sources.store, key.value))


def _locked(key: BuiltInKey) -> bool:
    """Whether the list is Pro and no licensed add-on supplies it."""
    from datetime import UTC, datetime

    from equicast.watchlists import ex_dividends_soon

    if key is not BuiltInKey.EX_DIVIDEND:
        return False
    return ex_dividends_soon([], lambda _: "", datetime.now(UTC).date()) is None


def _ex_dividend_dates(sources: _Sources, held: list[HeldInstrument]) -> dict[str, str] | None:
    from datetime import UTC, datetime

    from equicast.watchlists import ex_dividends_soon

    return ex_dividends_soon(
        [item.symbol for item in held], sources.market.ex_dividend, datetime.now(UTC).date()
    )


def _held_figures(sources: _Sources, held: list[HeldInstrument]) -> list[WatchlistQuote]:
    known = {item.symbol: item for item in held}
    # What the Screener does not know, the holding itself may.
    return [
        replace(
            quote,
            name=quote.name or known[quote.symbol].name,
            instrument_type=quote.instrument_type or known[quote.symbol].instrument_type,
            website=quote.website or known[quote.symbol].website,
        )
        for quote in sources.figures(list(known))
    ]


def _markets(sources: _Sources) -> list[WatchlistQuote]:
    from equicast.watchlists import market_symbols

    kinds = market_symbols()
    return [
        replace(
            quote,
            instrument_type=kinds[quote.symbol],
            currency="" if kinds[quote.symbol] in _NOT_MONEY else quote.currency,
        )
        for quote in sources.figures(list(kinds), native=True)
    ]


def _going_ex_dividend(sources: _Sources) -> list[WatchlistQuote]:
    held = sources.session.watchlists.holdings()
    dates = _ex_dividend_dates(sources, held) or {}
    soon = [item for item in held if item.symbol in dates]
    found = {quote.symbol: quote for quote in _held_figures(sources, soon)}
    return [replace(found[symbol], ex_dividend_date=day) for symbol, day in dates.items()]
