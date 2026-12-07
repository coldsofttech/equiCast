# Providers and calls

A provider is the thing you ask for market data. Today there is one, Yahoo Finance, and every
provider answers the same calls, so code written against one works with any.

## create_provider

```python
from pathlib import Path

from equicast_market.config import CacheTtls
from equicast_market.providers import Provider, create_provider

provider = create_provider(Provider.YAHOO_FINANCE, Path("cache"), CacheTtls(news=300))
```

| Argument | Meaning |
|---|---|
| `provider` | Which vendor to use. Today only `Provider.YAHOO_FINANCE`. |
| `cache_directory` | Folder where answers are kept between runs. |
| `ttls` | Optional `CacheTtls` to change how long answers are kept. See [Caching](caching.md). |

If the vendor's extra isn't installed, you get an `ImportError` naming what is missing.

## Calls

Every call takes a symbol such as `"MSFT"`. All of them can raise `MarketDataError`
(see [Errors](errors.md)).

| Call | Returns |
|---|---|
| `search(query, limit=10)` | A list of `Instrument`, best match first |
| `details(symbol)` | `InstrumentDetails`, or `None` |
| `quote(symbol)` | `Quote`, or `None` |
| `snapshots(symbols)` | A list of `Snapshot`; unknown symbols are left out |
| `history(symbol)` | Every daily `PriceBar`, oldest first |
| `recent_history(symbol, years=1)` | About that many years and a month of daily bars |
| `intraday(symbol, interval="1h")` | An `IntradaySeries`; `"1h"` covers six months, `"5m"` 60 days |
| `dividends(symbol)` | A list of `Dividend`, oldest first |
| `news(symbol)` | A list of `NewsArticle` |
| `profile(symbol)` | `CompanyProfile`, or `None` |
| `fundamentals(symbol)` | `Fundamentals`, or `None` |
| `events(symbol)` | A list of `MarketEvent` (earnings, rating changes, splits), oldest first |
| `fund_facts(symbol)` | `FundFacts`, empty if the vendor says nothing |
| `website(symbol)` | The web address, or an empty string |
| `market_open(symbol)` | `True`, `False`, or `None` if the vendor doesn't say |
| `icon(website)` | Image bytes, or `None` |

`snapshots`, `website`, `fund_facts` and `recent_history` are light lookups meant for filling the
Screener in bulk.

## News images

`fetch_news_image` downloads the thumbnail in `NewsArticle.image`. It returns the image bytes and
content type, or `None` if the address isn't allowed or doesn't give an image. It raises
`MarketDataError` if the download fails.

```python
from equicast_market.images import fetch_news_image

for article in provider.news("MSFT"):
    image = fetch_news_image(article.image)
```

Only `https` images from public addresses, on hosts already seen in the vendor's news, are fetched.
Learned hosts are saved in `ColdSoft Technologies/equiCast/config/news.json` under `%LOCALAPPDATA%`,
or `~/.local/share` where that isn't set.

## Fund and index websites

Websites for ETFs and indexes come from lists shipped with the package. You can add your own
`(keyword, website)` pairs, which are tried first. Each call replaces the pairs added before.

```python
from equicast_market.families import fund, index

fund.set_extra([("vanguard", "https://www.vanguard.co.uk")])
index.set_extra([("nikkei", "https://indexes.nikkei.co.jp")])
```

## Writing your own provider

Anything that has these methods satisfies `MarketDataProvider`, so code can accept the interface
instead of a specific vendor:

```python
from equicast_market import MarketDataProvider


def latest_price(provider: MarketDataProvider, symbol: str) -> float | None:
    quote = provider.quote(symbol)
    return None if quote is None else quote.price
```

Back to the [Python guide](../python.md).
