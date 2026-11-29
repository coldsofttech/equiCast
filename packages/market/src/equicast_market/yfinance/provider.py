"""Searches Yahoo Finance for instruments."""

import re
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import wraps
from typing import Any, TypeVar

from equicast_market import (
    CompanyProfile,
    Fundamentals,
    Instrument,
    InstrumentDetails,
    MarketDataError,
    NewsArticle,
    Officer,
    PriceBar,
)
from equicast_market.icons import fetch_favicon

_ISIN_LENGTH = 12
_NEWS_COUNT = 100
_T = TypeVar("_T")
# Yahoo drops connections when several requests for one page arrive at once, so these go one by one.
_YAHOO_LOCK = threading.Lock()


def _one_at_a_time(method: Callable[..., _T]) -> Callable[..., _T]:
    """Make a provider method wait for any other Yahoo Finance request to finish first."""

    @wraps(method)
    def wrapper(*args: Any, **kwargs: Any) -> _T:
        with _YAHOO_LOCK:
            return method(*args, **kwargs)

    return wrapper


def _number(value: Any) -> float | None:
    """Return a vendor value as a float, or ``None`` if it is missing or not a number."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if value == value else None  # NaN is not a number worth showing


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _address(info: dict[str, Any]) -> str:
    """Join the mailing address parts, e.g. ``One Apple Park Way, Cupertino, CA 95014``."""
    state_zip = " ".join(part for part in (_text(info.get("state")), _text(info.get("zip"))) if part)
    parts = [_text(info.get("address1")), _text(info.get("address2")), _text(info.get("city"))]
    return ", ".join(part for part in [*parts, state_zip] if part)


def _first_trade_date(info: dict[str, Any]) -> str:
    """Return the first day Yahoo has trading data for, as an ISO date; this is not a true IPO."""
    from datetime import UTC, datetime

    millis = _number(info.get("firstTradeDateMilliseconds"))
    seconds = _number(info.get("firstTradeDateEpochUtc"))
    stamp = millis / 1000 if millis is not None else seconds
    if stamp is None:
        return ""
    return datetime.fromtimestamp(stamp, tz=UTC).date().isoformat()


def _ceos(info: dict[str, Any]) -> tuple[Officer, ...]:
    """Return the officers whose title says CEO, with the title as Yahoo reports it."""
    for key in ("companyOfficers", "executiveTeam"):
        found = tuple(
            Officer(name=_text(person.get("name")), role=_text(person.get("title")))
            for person in info.get(key) or []
            if isinstance(person, dict)
            and _text(person.get("name"))
            and re.search(r"\bCEO\b|chief executive", _text(person.get("title")), re.IGNORECASE)
        )
        if found:
            return found
    return ()


def _ratio(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or not denominator:
        return None
    return numerator / denominator


def _dividends_last_year(ticker: Any) -> int:
    """Count the dividends paid in the last 12 months."""
    import pandas

    try:
        payments = ticker.dividends
        since = pandas.Timestamp.now(tz=payments.index.tz) - pandas.DateOffset(years=1)
        return int((payments.index >= since).sum())
    except Exception:
        return 0


def _article(item: dict[str, Any]) -> NewsArticle | None:
    """Turn one Yahoo news item into an article, or ``None`` if it has no title, link or date."""
    from datetime import datetime

    content = item.get("content") or item
    link = content.get("canonicalUrl") or content.get("clickThroughUrl") or {}
    url = _text(link.get("url") if isinstance(link, dict) else link or content.get("link"))
    title = _text(content.get("title"))
    stamp = _text(content.get("pubDate") or content.get("displayTime"))
    if not (url.startswith(("http://", "https://")) and title and stamp):
        return None
    try:
        published = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return None
    provider = content.get("provider") or {}
    thumbnail = content.get("thumbnail") or {}
    sizes = sorted(thumbnail.get("resolutions") or [], key=lambda size: size.get("width") or 0)
    image = _text((sizes[-1] if sizes else thumbnail).get("url") or thumbnail.get("originalUrl"))
    return NewsArticle(
        title=title,
        publisher=_text(provider.get("displayName")),
        url=url,
        published=published,
        summary=_text(content.get("summary")),
        image=image if image.startswith("https://") else "",
    )


def _website(symbol: str) -> str:
    """Return the company website Yahoo Finance has on record, or an empty string."""
    import yfinance

    try:
        return str(yfinance.Ticker(symbol).info.get("website") or "")
    except Exception:
        return ""


class YahooProvider:
    """Market data from Yahoo Finance."""

    def search(self, query: str, limit: int = 10) -> list[Instrument]:
        """Return the instruments Yahoo Finance matches to a ticker or name.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        import yfinance

        try:
            quotes: list[dict[str, Any]] = yfinance.Search(
                query, max_results=limit, news_count=0
            ).quotes
        except Exception as exc:
            raise MarketDataError("could not search Yahoo Finance") from exc
        found = [quote for quote in quotes if quote.get("symbol")]
        with ThreadPoolExecutor(max_workers=max(1, len(found))) as pool:
            websites = list(pool.map(lambda quote: _website(quote["symbol"]), found))
        return [
            Instrument(
                symbol=quote["symbol"],
                name=quote.get("longname") or quote.get("shortname") or "",
                exchange=quote.get("exchDisp") or quote.get("exchange") or "",
                instrument_type=quote.get("typeDisp") or quote.get("quoteType") or "",
                website=website,
            )
            for quote, website in zip(found, websites, strict=True)
        ]

    @_one_at_a_time
    def details(self, symbol: str) -> InstrumentDetails | None:
        """Return what Yahoo Finance has on record for a symbol, or ``None`` if it has nothing.

        The tax domicile is the country in the ISIN's first two letters.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        import yfinance

        try:
            ticker = yfinance.Ticker(symbol)
            info: dict[str, Any] = ticker.info or {}
        except Exception as exc:
            raise MarketDataError("could not load the instrument from Yahoo Finance") from exc
        if not info.get("quoteType"):
            return None
        try:
            isin = str(ticker.isin or "")
        except Exception:
            isin = ""
        isin = isin if len(isin) == _ISIN_LENGTH and isin[:2].isalpha() else ""
        return InstrumentDetails(
            symbol=symbol,
            name=info.get("longName") or info.get("shortName") or "",
            exchange=info.get("exchange") or "",
            quote_type=info.get("quoteType") or "",
            isin=isin,
            tax_domicile=isin[:2],
            website=info.get("website") or "",
        )

    @_one_at_a_time
    def profile(self, symbol: str) -> CompanyProfile | None:
        """Return the company profile Yahoo Finance has for a symbol, or ``None`` if none.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        import yfinance

        try:
            info: dict[str, Any] = yfinance.Ticker(symbol).info or {}
        except Exception as exc:
            raise MarketDataError("could not load the company profile from Yahoo Finance") from exc
        if not info.get("quoteType"):
            return None
        employees = _number(info.get("fullTimeEmployees"))
        return CompanyProfile(
            description=_text(info.get("longBusinessSummary")),
            sector=_text(info.get("sector")),
            industry=_text(info.get("industry")),
            website=_text(info.get("website")),
            address=_address(info),
            country=_text(info.get("country")),
            region=_text(info.get("region")),
            employees=int(employees) if employees is not None else None,
            first_trade_date=_first_trade_date(info),
            ceos=_ceos(info),
        )

    @_one_at_a_time
    def fundamentals(self, symbol: str) -> Fundamentals | None:
        """Return the figures Yahoo Finance reports for a symbol, or ``None`` if it has none.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        import yfinance

        try:
            ticker = yfinance.Ticker(symbol)
            info: dict[str, Any] = ticker.info or {}
        except Exception as exc:
            raise MarketDataError("could not load the figures from Yahoo Finance") from exc
        if not info.get("quoteType"):
            return None
        return Fundamentals(
            currency=str(info.get("currency") or ""),
            price=_number(info.get("regularMarketPrice") or info.get("currentPrice")),
            market_cap=_number(info.get("marketCap")),
            trailing_eps=_number(info.get("trailingEps")),
            trailing_pe=_number(info.get("trailingPE")),
            forward_pe=_number(info.get("forwardPE")),
            peg_ratio=_number(info.get("trailingPegRatio") or info.get("pegRatio")),
            price_to_book=_number(info.get("priceToBook")),
            price_to_sales=_number(info.get("priceToSalesTrailing12Months")),
            ev_to_ebitda=_number(info.get("enterpriseToEbitda")),
            forward_eps=_number(info.get("forwardEps")),
            free_cash_flow_per_share=_ratio(
                _number(info.get("freeCashflow")), _number(info.get("sharesOutstanding"))
            ),
            gross_margin=_number(info.get("grossMargins")),
            operating_margin=_number(info.get("operatingMargins")),
            profit_margin=_number(info.get("profitMargins")),
            return_on_equity=_number(info.get("returnOnEquity")),
            return_on_assets=_number(info.get("returnOnAssets")),
            debt_to_equity=_ratio(_number(info.get("debtToEquity")), 100.0),
            beta=_number(info.get("beta")),
            dividend_rate=_number(info.get("dividendRate")),
            payout_ratio=_number(info.get("payoutRatio")),
            dividends_last_year=_dividends_last_year(ticker),
            day_low=_number(info.get("regularMarketDayLow") or info.get("dayLow")),
            day_high=_number(info.get("regularMarketDayHigh") or info.get("dayHigh")),
            year_low=_number(info.get("fiftyTwoWeekLow")),
            year_high=_number(info.get("fiftyTwoWeekHigh")),
        )

    @_one_at_a_time
    def history(self, symbol: str) -> list[PriceBar]:
        """Return every daily bar Yahoo Finance has for a symbol, oldest first.

        Prices are adjusted for splits and dividends, so growth includes reinvested income.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        import yfinance

        try:
            frame = yfinance.Ticker(symbol).history(period="max", auto_adjust=True)
            frame = frame.dropna(subset=["Close"])
            return [
                PriceBar(
                    day=day.date(),
                    open=float(row["Open"]),
                    high=float(row["High"]),
                    low=float(row["Low"]),
                    close=float(row["Close"]),
                    volume=float(row["Volume"]),
                )
                for day, row in frame.iterrows()
            ]
        except Exception as exc:
            raise MarketDataError("could not load the price history from Yahoo Finance") from exc

    @_one_at_a_time
    def news(self, symbol: str) -> list[NewsArticle]:
        """Return the recent news Yahoo Finance has for a symbol, in the order Yahoo gives it.

        Raises:
            MarketDataError: If Yahoo Finance cannot be reached or returns unusable data.
        """
        import yfinance

        try:
            items = yfinance.Ticker(symbol).get_news(count=_NEWS_COUNT) or []
        except Exception as exc:
            raise MarketDataError("could not load the news from Yahoo Finance") from exc
        articles = (_article(item) for item in items if isinstance(item, dict))
        return [article for article in articles if article is not None]

    def icon(self, website: str) -> bytes | None:
        """Return the icon for a company website, or ``None`` if there is none.

        Raises:
            MarketDataError: If the icon service cannot be reached.
        """
        return fetch_favicon(website)
