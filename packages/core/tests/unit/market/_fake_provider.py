"""A scripted market data provider for the search tests."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from equicast.market import FundFacts, IntradaySeries

if TYPE_CHECKING:
    from equicast.market import (
        CompanyProfile,
        Dividend,
        Fundamentals,
        FundHoldings,
        Instrument,
        InstrumentDetails,
        NewsArticle,
        PriceBar,
        Quote,
    )


class FakeProvider:
    """Answers from ``results`` and records every call; a value that is an Exception is raised."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self.results: dict[str, Any] = {}
        self.history_by_symbol: dict[str, Any] = {}

    def _answer(self, name: str, *args: Any, default: Any = None) -> Any:
        self.calls.append((name, args))
        value = self.results.get(name, default)
        if isinstance(value, Exception):
            raise value
        return value

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        return self._answer("search", query, limit, default=[])  # type: ignore[no-any-return]

    def snapshots(self, symbols: list[str]) -> list[Any]:
        return self._answer("snapshots", symbols, default=[])  # type: ignore[no-any-return]

    def website(self, symbol: str) -> str:
        return self._answer("website", symbol, default="")  # type: ignore[no-any-return]

    def fund_facts(self, symbol: str) -> FundFacts:
        return self._answer("fund_facts", symbol, default=FundFacts())  # type: ignore[no-any-return]

    def fund_holdings(self, symbol: str) -> FundHoldings | None:
        return self._answer("fund_holdings", symbol)  # type: ignore[no-any-return]

    def recent_history(self, symbol: str, years: int = 1) -> list[PriceBar]:
        return self._answer("recent_history", symbol, default=[])  # type: ignore[no-any-return]

    def details(self, symbol: str) -> InstrumentDetails | None:
        return self._answer("details", symbol)  # type: ignore[no-any-return]

    def profile(self, symbol: str) -> CompanyProfile | None:
        return self._answer("profile", symbol)  # type: ignore[no-any-return]

    def fundamentals(self, symbol: str) -> Fundamentals | None:
        return self._answer("fundamentals", symbol)  # type: ignore[no-any-return]

    def history(self, symbol: str) -> list[PriceBar]:
        if symbol in self.history_by_symbol:
            self.calls.append(("history", (symbol,)))
            value = self.history_by_symbol[symbol]
            if isinstance(value, Exception):
                raise value
            return value  # type: ignore[no-any-return]
        return self._answer("history", symbol, default=[])  # type: ignore[no-any-return]

    def dividends(self, symbol: str) -> list[Dividend]:
        return self._answer("dividends", symbol, default=[])  # type: ignore[no-any-return]

    def ex_dividend(self, symbol: str) -> str:
        return self._answer("ex_dividend", symbol, default="")  # type: ignore[no-any-return]

    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries:
        return self._answer("intraday", symbol, interval, default=IntradaySeries())  # type: ignore[no-any-return]

    def news(self, symbol: str) -> list[NewsArticle]:
        return self._answer("news", symbol, default=[])  # type: ignore[no-any-return]

    def events(self, symbol: str) -> list[Any]:
        return self._answer("events", symbol, default=[])  # type: ignore[no-any-return]

    def quote(self, symbol: str) -> Quote | None:
        return self._answer("quote", symbol)  # type: ignore[no-any-return]

    def market_open(self, symbol: str) -> bool | None:
        return self._answer("market_open", symbol)  # type: ignore[no-any-return]

    def icon(self, website: str) -> bytes | None:
        return self._answer("icon", website)  # type: ignore[no-any-return]

    def called(self, name: str) -> list[tuple[Any, ...]]:
        return [args for called, args in self.calls if called == name]
