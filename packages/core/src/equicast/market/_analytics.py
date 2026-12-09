from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable
    from datetime import date

    from equicast_market import MarketDataProvider

    from equicast.models import DividendPayment, InstrumentStats, PriceRange


def _range(low: float | None, high: float | None) -> PriceRange | None:
    from equicast.models import PriceRange

    if low is None or high is None or low > high:
        return None
    return PriceRange(low, high)


class _AnalyticsMixin:
    """The figures ``MarketSearch`` works out from a vendor's history and fundamentals."""

    _provider: MarketDataProvider

    def cagr(self, symbol: str) -> dict[int, float | None]:
        """Return the compound annual growth rate over each trailing window, keyed by years.

        A window the instrument has no history for is ``None``.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast_metrics import CAGR, CAGR_YEARS

        from equicast.market._validation import _check_symbol

        prices = self._provider.history(_check_symbol(symbol))
        return {years: CAGR(years).calculate(prices) for years in CAGR_YEARS}

    def dividends(self, symbol: str, currency: str) -> list[DividendPayment]:
        """Return every dividend paid per share, oldest first, valued in ``currency``.

        Each payment is converted at the exchange rate of its own day, or the last one before
        it, rather than at today's. A payment is left unconverted when the security's currency is
        unknown or the vendor has no rates for the pair.

        Raises:
            ValidationError: If the symbol is empty or too long, or the currency is not a code.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast_screener import MINOR_UNITS

        from equicast._config import _catalog as catalog
        from equicast.errors import ValidationError
        from equicast.market._validation import _check_symbol
        from equicast.models import DividendPayment

        symbol = _check_symbol(symbol)
        length: int = catalog._section("market_limits", catalog._MARKET)["currency_length"]
        target = currency.strip().upper()
        if len(target) != length or not target.isalpha():
            raise ValidationError(f"currency must be a {length}-letter code")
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
        """Return a lookup of the ``base`` to ``target`` rate on a day, or ``None`` without any."""
        from bisect import bisect_right

        from equicast_market import MarketDataError

        from equicast._logs import _logger

        if base == target:
            return lambda _day: 1.0
        try:
            bars = self._provider.history(f"{base}{target}=X")
        except MarketDataError:
            _logger.warning(
                "no %s to %s rate available; amounts are left unconverted", base, target
            )
            return None
        if not bars:
            return None
        days = [bar.day for bar in bars]

        def rate(day: date) -> float:
            # The last rate on or before the day; a payment older than the history gets the first.
            return bars[max(bisect_right(days, day) - 1, 0)].close

        return rate

    def stats(self, symbol: str) -> InstrumentStats | None:
        """Return the key figures for a symbol, or ``None`` if the vendor does not know it.

        The dividend yield is the annual dividend over the price, and the P/E ratio is the price
        over trailing earnings per share, so neither depends on how the vendor formats its own
        ratios. The day and 52-week ranges fall back to the price history when the vendor has none.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast_metrics import (
            AnnualizedVolatility,
            DividendFrequency,
            MaxDrawdown,
            SharpeRatio,
            TrailingRange,
        )

        from equicast.market._validation import _check_symbol
        from equicast.models import InstrumentStats

        symbol = _check_symbol(symbol)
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

    def pressure(self, symbol: str) -> tuple[float, float] | None:
        """Return the ``(buyers, sellers)`` volume pressure over the last year, as fractions.

        ``None`` if there is not enough trading history.

        Raises:
            ValidationError: If the symbol is empty or too long.
            equicast_market.MarketDataError: If the vendor cannot be reached.
        """
        from equicast_metrics import BuySellPressure

        from equicast.market._validation import _check_symbol

        return BuySellPressure().calculate(self._provider.history(_check_symbol(symbol)))
