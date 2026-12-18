# Caching and settings

## The cache

Answers are saved in the market database (`market.db`) in the folder you pass to `create_provider`
and survive restarts, so asking again is fast and gentle on the vendor. A `cache.db` left by an
older version is deleted.

| Answer | Kept for |
|---|---|
| Details (name, exchange, website, domain) | 30 days |
| Company icons | 30 days when found, 1 day when a domain has none |
| Profile (sector, industry, description, officers) | 7 days |
| Search, fundamentals | 1 day |
| Price history, dividends, events, ex-dividend dates, fund holdings | 1 day |
| News | 15 minutes |
| Market open or closed | 1 minute |

Details, profiles and icons each have a table of their own in `market.db` (`cache_instruments`,
`cache_profiles` and `cache_icons`) with real columns rather than pickled values; everything else
is in the general `cache` table. An icon is kept once per domain, so every symbol (and every
website) on that domain shares it. If the vendor cannot be reached when one of these has expired,
the older answer is used instead of failing; for an icon the next refresh is then a day away.

Price history, news, events, dividends, fund holdings and whether a market is open are read from
what the background sync has stored, and asked of the vendor only when nothing is stored yet. A busy
database never fails a call: the answer is returned and stored on a later pass. News thumbnails are
kept too, up to 1000 for 30 days.

The background sync fetches each symbol's details, profile and icon along with its prices, so a
holding's name, sector and logo are ready before they are asked for.

Latest prices, snapshots, intraday bars, websites, fund facts and recent history are always fetched
fresh.

Failures are never saved. Neither is an answer the vendor doesn't have (`None` or an empty list),
except an empty search result.

## Clearing the cache

`create_provider` returns the general provider interface. To empty the cache from code, use
`CachedProvider`, which has `clear()`:

```python
from pathlib import Path

from equicast.market import CachedProvider
from equicast.market.providers import Provider, create_provider

provider = create_provider(Provider.YAHOO_FINANCE, Path("cache"))
if isinstance(provider, CachedProvider):
    provider.clear()  # the next lookups ask the vendor again
```

No file is held open between calls, so the cache folder can also be deleted at any time.

## Changing how long answers are kept

Pass a `CacheTtls` with your own times in seconds. Anything you leave out keeps its default.

```python
from pathlib import Path

from equicast.market import CacheTtls
from equicast.market.providers import Provider, create_provider

provider = create_provider(
    Provider.YAHOO_FINANCE,
    Path("cache"),
    CacheTtls(news=300, market_open=30),
)
```

## Request pacing

Yahoo Finance requests go out one at a time, at least a second apart. A failed request is tried
again up to three times, waiting longer each time, before a `MarketDataError` reaches you. A symbol
Yahoo Finance cannot find is not asked about again for 15 minutes. If the
vendor asks you to slow down, you get a `RateLimitError` instead.

`website`, `fund_facts` and `recent_history` are meant to be run many at a time, so they don't wait
their turn. A failure is tried again up to twice, and a rate limit is reported at once.

## The config file

The defaults live in `config/vendor.market.toml` and `config/yfinance.market.toml` inside the package:

| Section | What it sets |
|---|---|
| `[http]` | Request timeout (5 seconds) |
| `[yfinance]` | (in `yfinance.market.toml`) Pause between requests, retries and delays, how many news items to ask for, the quote fields |
| `[cache]` | Size from which stored values are compressed, and the compression level |
| `[icons]` | Icon source and the largest icon accepted |
| `[images]` | The largest news image accepted, and how many are kept and for how long |
| `[hosts]` | Image hosts trusted from the start, and where learned ones are saved |
| `[cache_ttl_seconds]` | How long each kind of answer is kept |

Back to the [Python guide](../python.md).
