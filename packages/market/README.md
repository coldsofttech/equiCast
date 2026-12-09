# equicast-market

The market data behind equiCast. Ask for a ticker and get back its latest price, price history,
dividends, news, company profile, fundamentals and upcoming events, all in the same clear shape.
Data comes from Yahoo Finance today, and the rest of equiCast only ever sees the answers, so where
the numbers come from can change without anything else changing.

## What you get

- **Search**: find stocks, ETFs, funds, indexes, currencies and crypto by ticker or company name.
- **Prices**: the latest price, daily price history (open, high, low, close, volume), and hourly or
  five-minute bars for a closer look at recent days.
- **Dividends**: every dividend or distribution paid per share, oldest first.
- **News**: recent headlines for a symbol, with publisher, link, summary and image.
- **Company profile**: description, sector, industry, website, address, country, employee count and
  chief executives.
- **Fundamentals**: market value, earnings per share, price-to-earnings, margins, returns, debt,
  beta, dividend rate, and the day and 52-week price range.
- **Events**: earnings (including the next expected date), analyst rating changes and stock splits.
- **Fund details**: fund family, category, expense ratio, launch date and beta for ETFs and funds.
- **Market open or closed**: whether a symbol's market is trading right now.
- **Company icons**: a small logo image for a company website, and `domain_of` to get the domain it comes from.
- **Many symbols at once**: a snapshot of the latest figures for a whole list of symbols in one go,
  which is what the Screener uses to fill its table.

## Good to know

- **Kind to Yahoo Finance**: requests go out one at a time, at least a second apart. A request that
  fails is tried again a few times, waiting a little longer each time, before you see an error.
- **Remembers answers**: results are saved on disk and shared across runs, so asking again is fast
  and light on the vendor. See [Keeping answers](#keeping-answers).
- **Clear errors**: if the data can't be fetched, you get a `MarketDataError` that says so, never a
  raw error from the vendor's library. If the vendor is asking you to slow down, you get a
  `RateLimitError`.
- **Missing data is not an error**: a symbol the vendor doesn't know gives `None` (or an empty
  list) rather than an exception. Figures the vendor doesn't report are `None`, so a missing number
  is never mistaken for zero.
- **Unofficial data**: Yahoo Finance data is unofficial. It may be delayed, incomplete or change
  without notice, so don't use it for trading decisions.

## Install

The market package is part of the equiCast workspace. From the repository root, `uv sync` installs
it with the rest. To use it from another project in the workspace, add it with
`uv add equicast-market`, plus the extras you need:

- `equicast-market[yfinance]` for Yahoo Finance.
- `equicast-market[cache]` for the disk cache.

It needs Python 3.11.5 or newer, and works on 3.11 (from 3.11.5), 3.12, 3.13, 3.14 and 3.15.

If you create a provider without its extra installed, you get an `ImportError` naming what is
missing.

## Quick start

```python
from pathlib import Path

from equicast_market.providers import Provider, create_provider

provider = create_provider(Provider.YAHOO_FINANCE, Path("cache"))

for match in provider.search("microsoft"):
    print(match.symbol, match.name, match.exchange)

quote = provider.quote("MSFT")
if quote is not None:
    print(quote.price, quote.currency)
```

The folder you pass (`cache` above) is where answers are kept.

## What you can ask for

Every request takes a symbol such as `"MSFT"`. Anything the vendor can't find comes back as `None`
or an empty list, as noted below.

| Ask for | Call | You get |
| --- | --- | --- |
| Matching instruments | `search("apple", limit=10)` | A list of `Instrument`, best match first |
| One instrument's details | `details("AAPL")` | `InstrumentDetails`, or `None` |
| Latest price | `quote("AAPL")` | `Quote`, or `None` |
| Latest figures, many symbols | `snapshots(["AAPL", "MSFT"])` | A list of `Snapshot`; unknown symbols are left out |
| Whole price history | `history("AAPL")` | A list of daily `PriceBar`, oldest first |
| A year of price history | `recent_history("AAPL", years=1)` | About that many years and a month of daily bars |
| Hourly or 5-minute bars | `intraday("AAPL", interval="1h")` | An `IntradaySeries` |
| Dividends | `dividends("AAPL")` | A list of `Dividend`, oldest first |
| News | `news("AAPL")` | A list of `NewsArticle` |
| Company profile | `profile("AAPL")` | `CompanyProfile`, or `None` |
| Fundamentals | `fundamentals("AAPL")` | `Fundamentals`, or `None` |
| Earnings, ratings, splits | `events("AAPL")` | A list of `MarketEvent`, oldest first |
| Fund details | `fund_facts("VOO")` | `FundFacts`, empty if the vendor says nothing |
| Company website | `website("AAPL")` | The web address, or an empty string |
| Market open now | `market_open("AAPL")` | `True`, `False`, or `None` if unknown |
| Company icon | `icon("https://apple.com")` | Image bytes, or `None` |

### Examples

```python
# Daily prices
for bar in provider.history("MSFT")[-5:]:
    print(bar.day, bar.open, bar.high, bar.low, bar.close, bar.volume)

# Hourly bars for the last six months, or interval="5m" for the last 60 days
series = provider.intraday("MSFT", interval="1h")
print(len(series.bars), series.session_start, series.session_end)

# Dividends
for dividend in provider.dividends("KO"):
    print(dividend.date, dividend.amount)

# Several symbols at once
for snapshot in provider.snapshots(["AAPL", "MSFT", "VOO"]):
    print(snapshot.symbol, snapshot.price, snapshot.change_percent, snapshot.dividend_yield)

# News
for article in provider.news("TSLA"):
    print(article.published, article.publisher, article.title, article.url)

# Earnings, analyst ratings and splits
for event in provider.events("NVDA"):
    print(event)

# Is the market open?
print(provider.market_open("AAPL"))
```

### What each answer holds

| Answer | Fields |
| --- | --- |
| `Instrument` | `symbol`, `name`, `exchange`, `instrument_type`, `website` |
| `InstrumentDetails` | `symbol`, `name`, `exchange`, `quote_type`, `isin`, `tax_domicile`, `website` |
| `Quote` | `price`, `previous_close`, `currency` |
| `Snapshot` | `symbol`, `name`, `exchange`, `currency`, `price`, `change_percent`, `market_cap`, `pe_ratio`, `dividend_yield`, `average_volume`, `sector`, `industry`, plus `circulating_supply` for crypto and `expiry` and `open_interest` for futures |
| `PriceBar` | `day`, `open`, `high`, `low`, `close`, `volume` |
| `IntradayBar` | `time`, `open`, `high`, `low`, `close`, `volume` |
| `IntradaySeries` | `bars`, `session_start`, `session_end` |
| `Dividend` | `date`, `amount` (in the currency the symbol is quoted in) |
| `NewsArticle` | `title`, `publisher`, `url`, `published`, `summary`, `image` |
| `CompanyProfile` | `description`, `sector`, `industry`, `website`, `address`, `country`, `region`, `employees`, `first_trade_date`, `ceos` |
| `Fundamentals` | `currency`, `price`, `market_cap`, `trailing_eps`, `trailing_pe`, `forward_pe`, `forward_eps`, `peg_ratio`, `price_to_book`, `price_to_sales`, `ev_to_ebitda`, `free_cash_flow_per_share`, `gross_margin`, `operating_margin`, `profit_margin`, `return_on_equity`, `return_on_assets`, `debt_to_equity`, `beta`, `dividend_rate`, `payout_ratio`, `dividends_last_year`, `day_low`, `day_high`, `year_low`, `year_high` |
| `FundFacts` | `family`, `category`, `expense_ratio` (in percent a year, so `0.03` means 0.03%), `inception`, `beta` |
| `MarketEvent` | One of `EarningsEvent` (`date`, `eps_estimate`, `reported_eps`, `surprise_pct`), `RatingEvent` (`date`, `firm`, `action`, `from_grade`, `to_grade`, price target fields) or `SplitEvent` (`date`, `ratio`) |
| `Officer` | `name`, `role` |

All of these can be imported from `equicast_market`, for example
`from equicast_market import Quote, PriceBar`.

## Keeping answers

Answers are saved in the folder you give `create_provider`, and survive restarts. How long each kind
of answer is kept:

| Answer | Kept for |
| --- | --- |
| Search results, instrument details, company profile, fundamentals | 1 day |
| Price history, dividends, events, company icons | 1 day |
| News | 15 minutes |
| Market open or closed | 1 minute |

Latest prices, snapshots and intraday bars are always fetched fresh.

To change how long something is kept, pass your own times in seconds:

```python
from equicast_market.config import CacheTtls

provider = create_provider(
    Provider.YAHOO_FINANCE,
    Path("cache"),
    CacheTtls(news=300, market_open=30),
)
```

Anything you leave out keeps its default.

## Handling errors

```python
from equicast_market import MarketDataError, RateLimitError

try:
    bars = provider.history("MSFT")
except RateLimitError:
    ...  # the vendor asked us to slow down; try again later
except MarketDataError as error:
    print(f"Could not get market data: {error}")
```

`RateLimitError` is a kind of `MarketDataError`, so catching `MarketDataError` alone covers both.

## Settings

Defaults such as the request timeout (5 seconds), the pause between requests (1 second), the number
of retries (3), how many news items to ask for (100) and the cache times above live in
`config/vendor.market.toml` and `config/yfinance.market.toml` inside the package.

## Logging

The package logs through Python's standard `logging` under the `equicast_market` name and stays
quiet unless your application turns logging on.

## More

- [Python guide](docs/guides/python.md)
- [Changelog](CHANGELOG.md)

Licensed under Apache-2.0.
