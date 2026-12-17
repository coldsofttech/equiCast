"""What holdings are worth now: value, profit or loss and its percentage, in the user's currency.

A holding costs its quantity times its average price, which an import keeps in the user's currency.
It is worth its quantity times the live price, converted from the currency the market quotes in.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from equicast._config import _catalog as catalog

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from equicast.models import Holding

    #: Looks up a symbol's latest price and the currency it is quoted in, or ``None`` if unknown.
    _QuoteOf = Callable[[str], tuple[float, str] | None]
    #: Looks up many symbols at once; a symbol it does not answer for is unknown.
    _QuotesOf = Callable[[list[str]], dict[str, tuple[float, str] | None]]


#: Longest a request waits for the vendor's prices before valuing what it has.
_WAIT_SECONDS: float = catalog._section("valuation", catalog._MARKET)["wait_seconds"]
_MAX_WORKERS: int = catalog._section("valuation", catalog._MARKET)["max_workers"]
QUOTE_BATCH_SIZE: int = catalog._section("valuation", catalog._MARKET)["batch_size"]


@dataclass(frozen=True)
class Valuation:
    """The cost and worth of a position or a group of them."""

    cost: float
    value: float
    #: The live price in the user's currency; ``None`` while it is unknown, valuing at cost.
    price: float | None = None

    @property
    def profit(self) -> float:
        """Return what the position is worth over what it cost."""
        return self.value - self.cost

    @property
    def profit_pct(self) -> float:
        """Return the profit as a percentage of the cost, or 0 when nothing was paid."""
        return self.profit / self.cost * 100 if self.cost > 0 else 0.0


@dataclass(frozen=True)
class _BaseValuation:
    """A holding's price and average cost in the currency its market quotes."""

    currency: str
    price: float
    average_price: float
    #: ``True`` when the cost was worked out at today's exchange rate, not from what was paid.
    approximate: bool


def total_of(valuations: Iterable[Valuation]) -> Valuation:
    """Return the sum of several valuations."""
    items = list(valuations)
    return Valuation(sum(v.cost for v in items), sum(v.value for v in items))


class Valuer:
    """Values holdings in one currency, looking each price and exchange rate up once.

    Give ``quotes_of`` to price many symbols in one request each, instead of asking for them one
    by one through ``quote_of``, which then only answers for a single symbol on demand.
    """

    def __init__(
        self, quote_of: _QuoteOf, currency: str, quotes_of: _QuotesOf | None = None
    ) -> None:
        self._quote_of = quote_of
        self._quotes_of = quotes_of
        self._currency = currency.upper()
        self._quotes: dict[str, tuple[float, str] | None] = {}

    def _quote(self, symbol: str) -> tuple[float, str] | None:
        if symbol not in self._quotes:
            self._quotes[symbol] = self._quote_of(symbol)
        return self._quotes[symbol]

    def warm(self, symbols: Iterable[str]) -> None:
        """Look up the prices of these symbols, and the rates they need, side by side.

        Valuing afterwards then finds every quote already in hand instead of asking one by one.
        """
        from equicast.imports import split_currency

        self._fetch(list(symbols))
        majors = {
            split_currency(quote[1] or self._currency)[0]
            for quote in self._quotes.values()
            if quote
        }
        self._fetch([f"{m}{self._currency}=X" for m in majors if m != self._currency])

    def _fetch(self, symbols: list[str]) -> None:
        from equicast.holdings._valuation_fetch import _fetch_batches, _fetch_each

        todo = [s for s in dict.fromkeys(symbols) if s not in self._quotes]
        if not todo:
            return
        # A price the vendor is slow to give is left unknown for now, so a page never hangs on it.
        if self._quotes_of is None:
            found = _fetch_each(self._quote_of, todo, _MAX_WORKERS, _WAIT_SECONDS)
        else:
            found = _fetch_batches(
                self._quotes_of, todo, QUOTE_BATCH_SIZE, _MAX_WORKERS, _WAIT_SECONDS
            )
        self._quotes.update(found)

    @property
    def currency(self) -> str:
        """Return the user's currency, which every value is in."""
        return self._currency

    def quoted_currency(self, symbol: str) -> str | None:
        """Return the currency the symbol is quoted in, or ``None`` if its price is unknown."""
        quote = self._quote(symbol)
        return None if quote is None else quote[1] or self._currency

    def price(self, symbol: str) -> float | None:
        """Return the symbol's price per unit in the user's currency, or ``None`` if unknown."""
        from equicast.imports import split_currency

        quote = self._quote(symbol)
        if quote is None:
            return None
        price, quoted = quote
        major, divisor = split_currency(quoted or self._currency)
        if major == self._currency:
            return price / divisor
        rate = self._quote(f"{major}{self._currency}=X")
        return price / divisor * rate[0] if rate else None

    def base(
        self, holding: Holding, bought: tuple[float, float, str] | None = None
    ) -> _BaseValuation | None:
        """Return a holding in the currency its market quotes, or ``None`` if that is unknown.

        The cost comes from what the buys paid when ``bought`` (shares, amount, currency) is given
        and in that currency; otherwise it is the cost at today's exchange rate, which is flagged
        as approximate. A holding quoted in the user's currency has no separate base.
        """
        return self.base_of(holding.ticker, holding.average_price, bought)

    def base_of(
        self,
        symbol: str,
        average_price: float,
        bought: tuple[float, float, str] | None = None,
    ) -> _BaseValuation | None:
        """Return a symbol held at an average price in the currency its market quotes.

        Works as :meth:`base` for a position that is not an account holding, such as a pie's.
        """
        from equicast.imports import split_currency

        quote = self._quote(symbol)
        if quote is None:
            return None
        major, divisor = split_currency(quote[1] or self._currency)
        if major == self._currency:
            return None
        price = quote[0] / divisor
        if bought and bought[0] > 0 and bought[2] == major:
            average = bought[1] / bought[0]
            return _BaseValuation(major, price, average, False)
        user_price = self.price(symbol)
        if not user_price:
            return None
        return _BaseValuation(major, price, average_price * price / user_price, True)

    def value(self, holding: Holding) -> Valuation:
        """Return a holding's worth, which is its cost while its price is unknown."""
        return self.position(holding.ticker, holding.quantity, holding.average_price)

    def position(self, symbol: str, quantity: float, average_price: float) -> Valuation:
        """Return what a quantity of a symbol is worth, its cost if the price is unknown."""
        cost = quantity * average_price
        price = self.price(symbol)
        if price is None:
            return Valuation(cost, cost)
        return Valuation(cost, quantity * price, price)
