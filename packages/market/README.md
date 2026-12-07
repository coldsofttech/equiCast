# equicast-market

The market data equiCast works with: quotes, price history, dividends, news, company profiles,
fundamentals and events, all in one vendor-neutral shape. A data vendor sits behind a common
`MarketDataProvider`, so the rest of equiCast never depends on where the numbers come from.

## What it does

- **One shape for every vendor**: the same `Quote`, `PriceBar`, `Dividend`, `NewsArticle` and other
  models, whichever vendor answers.
- **Yahoo Finance included**: search, snapshots, history, intraday bars, news, events, company
  profiles and icons. Yahoo data is unofficial and may be delayed or change without notice.
- **Kind to the vendor**: requests are paced and retried, and a vendor that is limiting requests is
  reported as a `RateLimitError`.
- **A disk cache**: answers are kept for a day by default, and `CacheTtls` says how long each kind
  of answer is kept.
- **Plain errors**: a vendor that cannot be reached gives a `MarketDataError`, never a raw
  vendor exception.

## Install

The market package is part of the equiCast workspace. From the repository root, `uv sync` installs
it with the rest. To use it from another project in the workspace, add it with
`uv add equicast-market`, and add the extras you need:

- `equicast-market[yfinance]` for Yahoo Finance.
- `equicast-market[cache]` for the disk cache.

It needs Python 3.15 or newer.

## Use it

```python
from pathlib import Path

from equicast_market.providers import Provider, create_provider

provider = create_provider(Provider.YAHOO_FINANCE, Path("cache"))

provider.search("microsoft")  # instruments matching a ticker or name
provider.quote("MSFT")  # the latest price, or None
provider.history("MSFT")  # every daily bar, oldest first
```

Settings such as the request timeout and how long each kind of answer is cached are read from
`config/vendor.market.toml`.

## More

- [Changelog](CHANGELOG.md)

Licensed under Apache-2.0.
