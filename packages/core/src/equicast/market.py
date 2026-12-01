"""Searching market data for instruments, whichever vendor supplies it."""

from bisect import bisect_right
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Self

from equicast_market import (
    CompanyProfile,
    Instrument,
    InstrumentDetails,
    IntradaySeries,
    MarketDataError,
    MarketDataProvider,
    MarketEvent,
    NewsArticle,
    PriceBar,
    Quote,
    Snapshot,
)
from equicast_market.cache import CachedProvider, CacheTtls
from equicast_market.providers import Provider, create_provider
from equicast_metrics import (
    CAGR,
    CAGR_YEARS,
    AnnualizedVolatility,
    BuySellPressure,
    DividendFrequency,
    MaxDrawdown,
    SharpeRatio,
    TrailingRange,
)
from equicast_screener.currencies import MINOR_UNITS
from equicast_screener.store import ScreenerStore

from equicast.config import catalog
from equicast.errors import ValidationError
from equicast.logs import logger
from equicast.models import DividendPayment, InstrumentStats, PriceRange

_LIMITS = catalog.section("market_limits")
MAX_QUERY_LENGTH: int = _LIMITS["query_length"]
MAX_SYMBOL_LENGTH: int = _LIMITS["symbol_length"]
MAX_RESULTS: int = _LIMITS["results"]
MAX_WEBSITE_LENGTH: int = _LIMITS["website_length"]
MAX_NEWS_DAYS: int = _LIMITS["news_days"]
CACHE_TTLS = CacheTtls(**catalog.section("market_ttl_seconds", catalog.CACHES))
CURRENCY_LENGTH = 3

# What the Screener's data calls each type, as the search shows it.
_TYPE_NAMES = {
    "EQUITY": "Equity",
    "ETF": "ETF",
    "MUTUALFUND": "Mutual Fund",
    "INDEX": "Index",
    "CURRENCY": "Currency",
    "FUTURE": "Future",
    "CRYPTOCURRENCY": "Cryptocurrency",
}


def _range(low: float | None, high: float | None) -> PriceRange | None:
    if low is None or high is None or low > high:
        return None
    return PriceRange(low, high)


class MarketSearch:
    """Find instruments by ticker or name through a market data provider."""

    def __init__(self, provider: MarketDataProvider, local: ScreenerStore | None = None) -> None:
        self._provider = provider
        self._local = local

    @classmethod
    def for_provider(
        cls, provider: Provider, cache_directory: Path, local: ScreenerStore | None = None
    ) -> Self:
        """Return a search over the named vendor, with its answers cached under a directory.

        With a local store, a search the vendor cannot answer is answered from it.

        Raises:
            ImportError: If the vendor's extra is not installed.
        """
        return cls(create_provider(provider, cache_directory, CACHE_TTLS), local)

    def clear_cache(self) -> None:
        """Forget the cached answers and the Screener's data, so both are downloaded again."""
        logger.info("clearing the market cache and the Screener's data")
        if isinstance(self._provider, CachedProvider):
            self._provider.clear()
        if self._local is not None:
            self._local.clear()

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        """Return the instruments matching a ticker or name, best match first.

        Raises:
            ValidationError: If the query is empty or too long, or the limit is out of range.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        query = query.strip()
        if not query:
            raise ValidationError("query must not be empty")
        if len(query) > MAX_QUERY_LENGTH:
            raise ValidationError(f"query must be at most {MAX_QUERY_LENGTH} characters")
        if not 1 <= limit <= MAX_RESULTS:
            raise ValidationError(f"limit must be between 1 and {MAX_RESULTS}")
        failure: MarketDataError | None = None
        try:
            found = self._provider.search(query, limit)
        except MarketDataError as exc:
            found, failure = [], exc
        if not found and self._local is not None:
            found = [
                Instrument(
                    symbol=row.symbol,
                    name=row.name,
                    exchange=row.exchange,
                    instrument_type=_TYPE_NAMES.get(row.instrument_type, row.instrument_type),
                )
                for row in self._local.search(query, limit)
            ]
        if not found and failure is not None:
            raise failure
        return found

    def snapshots(self, symbols: list[str]) -> list[Snapshot]:
        """Return the latest figures for many symbols at once; unknown symbols are left out.

        Raises:
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        return self._provider.snapshots(symbols)

    def lookup_website(self, symbol: str) -> str:
        """Return the website of a company or fund family, or an empty string if there is none.

        A light lookup for filling the Screener, never cached.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        return self._provider.website(symbol)

    def lookup_history(self, symbol: str) -> list[PriceBar]:
        """Return about a year of daily bars for a symbol, oldest first; empty if there are none.

        A light lookup for filling the Screener, never cached.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        return self._provider.recent_history(symbol)

    def details(self, symbol: str) -> InstrumentDetails | None:
        """Return the details of one instrument, or ``None`` if the vendor does not know it.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        return self._provider.details(symbol)

    def cagr(self, symbol: str) -> dict[int, float | None]:
        """Return the compound annual growth rate over each trailing window, keyed by years.

        A window the instrument has no history for is ``None``.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        prices = self._provider.history(symbol)
        return {years: CAGR(years).calculate(prices) for years in CAGR_YEARS}

    def history(self, symbol: str) -> list[PriceBar]:
        """Return every daily bar for a symbol, oldest first; empty if the vendor has none.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        return self._provider.history(symbol)

    def dividends(self, symbol: str, currency: str) -> list[DividendPayment]:
        """Return every dividend paid per share, oldest first, valued in ``currency``.

        Each payment is converted at the exchange rate of its own day, or the last one before
        it, rather than at today's. A payment is left unconverted when the security's currency is
        unknown or the vendor has no rates for the pair.

        Raises:
            ValidationError: If the symbol is empty or too long, or the currency is not a code.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        target = currency.strip().upper()
        if len(target) != CURRENCY_LENGTH or not target.isalpha():
            raise ValidationError(f"currency must be a {CURRENCY_LENGTH}-letter code")
        payments = self._provider.dividends(symbol)
        if not payments:
            return []
        facts = self._provider.fundamentals(symbol)
        quoted = facts.currency if facts else None
        divisor = 100 if quoted in MINOR_UNITS else 1
        paid = MINOR_UNITS.get(quoted or "", quoted)
        rates = self._rates(paid, target) if paid else None
        found: list[DividendPayment] = []
        for payment in payments:
            amount = payment.amount / divisor
            rate = rates(payment.date) if rates else None
            found.append(
                DividendPayment(
                    date=payment.date,
                    amount=amount,
                    currency=paid,
                    converted=amount * rate if rate is not None else None,
                    rate=rate,
                )
            )
        return found

    def _rates(self, base: str, target: str) -> Callable[[date], float | None] | None:
        """Return a lookup of the ``base`` to ``target`` rate on a day, or ``None`` without rates."""
        if base == target:
            return lambda _day: 1.0
        try:
            bars = self._provider.history(f"{base}{target}=X")
        except MarketDataError:
            logger.warning("no %s to %s rate available; amounts are left unconverted", base, target)
            return None
        if not bars:
            return None
        days = [bar.day for bar in bars]

        def rate(day: date) -> float:
            # The last rate on or before the day; a payment older than the history gets the first.
            return bars[max(bisect_right(days, day) - 1, 0)].close

        return rate

    def intraday(self, symbol: str, interval: str = "1h") -> IntradaySeries:
        """Return hourly (``1h``, six months) or five-minute (``5m``, 60 days) bars, oldest first.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        return self._provider.intraday(symbol, interval)

    def stats(self, symbol: str) -> InstrumentStats | None:
        """Return the key figures for a symbol, or ``None`` if the vendor does not know it.

        The dividend yield is the annual dividend over the price, and the P/E ratio is the price
        over trailing earnings per share, so neither depends on how the vendor formats its own
        ratios. The day and 52-week ranges fall back to the price history when the vendor has none.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        facts = self._provider.fundamentals(symbol)
        if facts is None:
            return None
        bars = self._provider.history(symbol)
        price = facts.price if facts.price is not None else (bars[-1].close if bars else None)
        day = _range(facts.day_low, facts.day_high)
        year = _range(facts.year_low, facts.year_high)
        if bars:
            if day is None:
                day = _range(bars[-1].low, bars[-1].high)
            if year is None:
                span = TrailingRange().calculate(bars)
                year = _range(*span) if span else None
        pe = facts.trailing_pe
        if price is not None and facts.trailing_eps and facts.trailing_eps > 0:
            pe = price / facts.trailing_eps
        rate = facts.dividend_rate
        return InstrumentStats(
            currency=facts.currency,
            price=price,
            market_cap=facts.market_cap,
            pe_ratio=pe,
            beta=facts.beta,
            volatility=AnnualizedVolatility().calculate(bars),
            dividend_yield=rate / price if rate and price else None,
            dividend_rate=rate,
            dividend_frequency=DividendFrequency().calculate(facts.dividends_last_year),
            payout_ratio=facts.payout_ratio,
            forward_pe=facts.forward_pe,
            peg_ratio=facts.peg_ratio,
            price_to_book=facts.price_to_book,
            price_to_sales=facts.price_to_sales,
            ev_to_ebitda=facts.ev_to_ebitda,
            trailing_eps=facts.trailing_eps,
            forward_eps=facts.forward_eps,
            free_cash_flow_per_share=facts.free_cash_flow_per_share,
            gross_margin=facts.gross_margin,
            operating_margin=facts.operating_margin,
            profit_margin=facts.profit_margin,
            return_on_equity=facts.return_on_equity,
            return_on_assets=facts.return_on_assets,
            debt_to_equity=facts.debt_to_equity,
            sharpe_ratio=SharpeRatio().calculate(bars),
            max_drawdown=MaxDrawdown().calculate(bars),
            day=day,
            year=year,
        )

    def profile(self, symbol: str) -> CompanyProfile | None:
        """Return the company profile for a symbol, or ``None`` if the vendor has none.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        return self._provider.profile(symbol)

    def pressure(self, symbol: str) -> tuple[float, float] | None:
        """Return the ``(buyers, sellers)`` volume pressure over the last year, as fractions.

        ``None`` if there is not enough trading history.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        return BuySellPressure().calculate(self._provider.history(symbol))

    def news(self, symbol: str, days: int = 30) -> list[NewsArticle]:
        """Return the news from the last ``days`` days for a symbol, newest first.

        Raises:
            ValidationError: If the symbol is empty or too long, or the days are out of range.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        if not 1 <= days <= MAX_NEWS_DAYS:
            raise ValidationError(f"days must be between 1 and {MAX_NEWS_DAYS}")
        since = datetime.now(UTC) - timedelta(days=days)
        recent = [
            article
            for article in self._provider.news(symbol)
            if article.published.astimezone(UTC) >= since
        ]
        return sorted(recent, key=lambda article: article.published, reverse=True)

    def events(self, symbol: str) -> list[MarketEvent]:
        """Return the earnings, analyst rating changes and splits for a symbol, oldest first.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        return self._provider.events(symbol)

    def quote(self, symbol: str) -> Quote | None:
        """Return the latest price for a symbol, or ``None`` if the vendor has none.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        return self._provider.quote(symbol)

    def market_open(self, symbol: str) -> bool | None:
        """Return whether the symbol's market is open now, or ``None`` if the vendor does not say.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        symbol = symbol.strip()
        if not symbol or len(symbol) > MAX_SYMBOL_LENGTH:
            raise ValidationError(f"symbol must be between 1 and {MAX_SYMBOL_LENGTH} characters")
        return self._provider.market_open(symbol)

    def icon(self, website: str) -> bytes | None:
        """Return the icon image for a company website, or ``None`` if there is none.

        Raises:
            ValidationError: If the website is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        website = website.strip()
        if not website or len(website) > MAX_WEBSITE_LENGTH:
            raise ValidationError(f"website must be between 1 and {MAX_WEBSITE_LENGTH} characters")
        return self._provider.icon(website)
