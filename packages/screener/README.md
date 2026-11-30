# equicast-screener

The Screener behind equiCast: a local copy of market figures for every known security, kept up to
date in the background, that you can filter, sort and search without waiting on a data vendor.
It builds on `equicast-market` and keeps its data in its own database file.

## What it does

- **Covers every kind of security**: stocks, ETFs, funds, indexes, currencies, futures and crypto,
  from listings that ship with the package.
- **Filters and sorts**: by region, exchange, sector, industry, market cap, price, day change, P/E,
  dividend yield and one-year growth, with paging.
- **Searches** by symbol or name, best match first.
- **Shows a company once**: a stock listed on several exchanges appears on its main exchange only,
  unless you ask for every listing.
- **Compares in dollars**: market caps in other currencies are converted to US dollars, and figures
  that cannot be real are ignored.
- **Works offline**: screens read from the local copy, so they are instant and never wait on the
  vendor.

## Install

The Screener is part of the equiCast workspace. From the repository root, `uv sync` installs it
with the rest. To use it from another project in the workspace, add it with
`uv add equicast-screener`.

It needs Python 3.15 or newer.

## Use it

```python
from pathlib import Path

from equicast_screener import ScreenerStore, ScreenerSync, ScreenFilter

store = ScreenerStore(Path("screener.db"))
sync = ScreenerSync(store, provider.snapshots)  # any function that returns snapshots for symbols
sync.run()  # fills the store; or sync.start() to refresh in the background

page = store.query(ScreenFilter(region="us", sector="Technology", market_cap_min=1e10))
for row in page.rows:
    print(row.symbol, row.name, row.price, row.market_cap_usd)

store.search("micro", 5)  # finds Microsoft
```

`provider` is any `equicast-market` provider. Pass `website=` and `history=` too, and each security
also gets its website, one-year growth and a year of weekly closes.

## Keeping it up to date

A refresh adds new securities, fetches the figures for those without any or with old ones, and saves
after every batch, so it can stop at any time and carry on later.

- **Refresh mode**: `daily`, `weekly` or `manual`, set with `set_refresh_mode`. `start_if_due()`
  refreshes only when the mode says it is time.
- **Threads**: `set_threads` chooses how many requests run at once; `0` is one after another.
- **Progress**: `status()` tells whether a refresh is running, how far it is, and whether it is
  waiting out a vendor limit.
- **Vendor limits**: when the vendor limits requests, the refresh pauses and carries on by itself.
- **How often things refresh**: prices every day, market cap, P/E, dividend yield and volume weekly,
  and names, sectors and industries monthly.

## Updating the shipped listings

The securities the Screener starts from ship with the package. A maintainer can rebuild them from
Yahoo Finance with the tool in `tools/`:

```
uv run python packages/screener/tools/listing.py
```

- **Choose what to rebuild**: `--region` (such as `us`, `uk`, `europe`) and `--type` (such as
  `equity`, `etf`, `index`) each take one or more values, and only those files are rewritten. Run
  it with `--help` for the full list.
- **Add more indexes**: `--index-pages N` also adds the first N pages (100 each) of Yahoo's US
  index list.
- **What to expect**: it needs the network and takes several minutes, because requests are spaced
  out to stay under Yahoo's limits. It installs `yfinance` for itself if it is missing.
- **Afterwards**: review the changes and commit them. The files are generated, so don't edit them
  by hand.

## Errors

Everything the Screener raises is a `ScreenerError`. A screen or a setting it does not offer raises
a `ScreenerInputError` (also a `ValueError`), and a database it cannot open or read raises a
`ScreenerDatabaseError`.

## More

- [Screener guide](../../docs/screener.md): how the data and refresh work, and the known limits.
- [Changelog](CHANGELOG.md)

Licensed under Apache-2.0.
