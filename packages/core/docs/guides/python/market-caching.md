# Caching and settings

## The disk cache

Answers are saved in the folder you pass to `create_provider` and survive restarts, so asking again
is fast and gentle on the vendor. This needs the `diskcache` package.

| Answer | Kept for |
|---|---|
| Search, details, profile, fundamentals | 1 day |
| Price history, dividends, events, ex-dividend dates, fund holdings, company icons | 1 day |
| News | 15 minutes |
| Market open or closed | 1 minute |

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
again up to three times, waiting longer each time, before a `MarketDataError` reaches you. If the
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
| `[images]` | The largest news image accepted |
| `[hosts]` | Image hosts trusted from the start, and where learned ones are saved |
| `[cache_ttl_seconds]` | How long each kind of answer is kept |

Back to the [Python guide](../python.md).
