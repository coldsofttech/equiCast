# Python guide

Everything `equicast-market` does is available as plain Python. You create a provider, ask it
for a symbol, and get back simple, typed results. The package never exits the process, and a
vendor problem always reaches you as a `MarketDataError`.

```python
from pathlib import Path

from equicast_market.providers import Provider, create_provider

provider = create_provider(Provider.YAHOO_FINANCE, Path("cache"))

quote = provider.quote("MSFT")
if quote is not None:
    print(quote.price, quote.currency)

for bar in provider.history("MSFT")[-5:]:
    print(bar.day, bar.close)
```

## Contents

| Page | What it covers |
|---|---|
| [Providers and calls](python/providers.md) | `create_provider`, `Provider`, every call a provider answers, news images and websites |
| [Models](python/models.md) | The results you get back and their fields |
| [Caching and settings](python/caching.md) | The disk cache, `CacheTtls`, request pacing and the config file |
| [Errors](python/errors.md) | `MarketDataError`, `RateLimitError` and how to handle them |

## Installation

`equicast-market` needs Python 3.11.5 or newer. Inside the equiCast workspace, `uv sync` from the
repository root installs it. From another project in the workspace:

```bash
uv add equicast-market
```

The package is not published to PyPI. Outside the workspace, install it from GitHub:

```bash
pip install "equicast-market[yfinance,cache] @ git+https://github.com/coldsofttech/equiCast.git#subdirectory=packages/market"
```

Add the extras you need:

- `equicast-market[yfinance]` for Yahoo Finance.
- `equicast-market[cache]` for the disk cache.

```python
import equicast_market

print(equicast_market.__version__)  # 0.1.0
```

## What is public

Names without a leading underscore are the public API. The top-level package loads its names the
first time you use them, so `import equicast_market` stays fast.

```text
equicast_market
├── (top level)   the models, MarketDataProvider, MarketDataError, RateLimitError, __version__
├── providers     create_provider, Provider
├── config        CacheTtls
├── cache         CachedProvider
├── images        fetch_news_image
└── families      adding your own fund family and index provider websites
```

```python
from equicast_market import MarketDataError, PriceBar, Quote
from equicast_market.config import CacheTtls
from equicast_market.providers import Provider, create_provider
```

## Conventions

- **Missing is not an error.** An unknown symbol gives `None` or an empty list, never an exception.
- **Missing numbers are `None`.** A figure the vendor doesn't report is never filled in with zero.
- **Oldest first.** Lists of bars, dividends and events run from oldest to newest.
- **One failure type.** Anything that goes wrong with a vendor is a `MarketDataError`.

Back to the [README](../../README.md).
