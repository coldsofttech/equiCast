# equicast-screener

The Screener behind equiCast. It keeps a local copy of market figures for every known security,
updates it in the background, and lets you filter, sort and search it without waiting on a data
vendor. The figures come through `equicast-market`.

## What you get

- **Every kind of security**: stocks, ETFs, mutual funds, indexes, currencies, futures and crypto,
  from listings that ship with the package.
- **Filters**: region, exchange, sector, industry, market cap, price, day change, P/E, dividend
  yield, growth, volume, beta and volatility, plus filters for funds, currencies, futures and
  crypto.
- **Sorting and paging**: by size, price, day change, growth, volume, volatility, expiry, symbol or
  name.
- **Search**: by part of a symbol or name, best match first.
- **Filter values**: the exchanges, sectors, industries, fund families and categories you can pick
  from, with how many securities have each.
- **Extra detail**: websites, fund facts, one-year growth, volatility and a year of weekly closes.
- **Scopes**: choose which securities get that extra detail, and see how many that is.

## Good to know

- **Screens never wait**: they read the local copy, so they are quick and work offline.
- **The first refresh is long**: it covers every listed security. It saves as it goes, so you can
  stop it and carry on later.
- **Kind to the vendor**: when requests are being limited, a refresh pauses and carries on by
  itself.
- **A company appears once**: a stock listed on several exchanges shows on its main one, unless you
  ask for every listing.
- **Comparable sizes**: market caps are converted to US dollars, and values that can't be real are
  ignored.
- **Safe to delete**: everything downloaded can be fetched again. Deleting the database file also
  resets your refresh settings.

## Install

The Screener is part of the equiCast workspace. From the repository root, `uv sync` installs it
with the rest. To use it from another project in the workspace, add it with
`uv add equicast-screener`.

It needs Python 3.11.5 or newer.

## Quick start

```python
from pathlib import Path

from equicast_market.providers import Provider, create_provider
from equicast_screener import ScreenerStore, ScreenerSync, ScreenFilter

provider = create_provider(Provider.YAHOO_FINANCE, Path("cache"))
store = ScreenerStore(Path("screener.db"))
sync = ScreenerSync(store, provider.snapshots)
sync.run()  # or sync.start() to refresh in the background

page = store.query(ScreenFilter(region="us", sector="Technology", market_cap_min=1e10))
for row in page.rows:
    print(row.symbol, row.name, row.price, row.market_cap_usd)

store.search("micro", 5)
```

For the extra detail, also pass `website=provider.website`, `fund_facts=provider.fund_facts` and
`history=lambda symbol, years: provider.history(symbol)`.

## Keeping it up to date

| You want to | Use |
| --- | --- |
| Refresh now and wait | `sync.run()` |
| Refresh in the background | `sync.start()` |
| Refresh only when it is time | `sync.start_if_due()` |
| Choose how often | `sync.set_refresh_mode("daily")`, `"weekly"` or `"manual"` |
| Send several requests at once | `sync.set_threads(4)` |
| See progress | `sync.status()` |
| Stop | `sync.stop()` |
| Forget the downloaded securities, keeping settings | `store.clear()` |

Prices are refreshed daily, growth and figures such as market cap and P/E weekly, and names,
sectors, industries and websites monthly.

## Adding your own securities

Add securities that the shipped list lacks, or correct ones it has:

```python
from equicast_screener import set_extra_listings, valid_listing

entry = valid_listing({"symbol": "ABC.L", "type": "EQUITY", "name": "ABC plc"})
if entry is not None:
    set_extra_listings([entry])
```

`default_scope()` gives the scope a new user starts with, and `LOOKUPS_PER_SECOND` is how many securities are looked up per second before a speed has been measured.

`MINOR_UNITS` maps currencies quoted in a small unit, such as `GBp` for pence, to the main one.

## Handling errors

Everything the Screener raises is a `ScreenerError`:

- `ScreenerInputError` (also a `ValueError`): a screen, scope or setting it doesn't offer.
- `ScreenerDatabaseError`: the database file can't be opened or read.

A refresh that can't reach the vendor reports `state == "failed"` and the reason in
`sync.status()`.

## Logging

Messages go to the `equicast.screener` logger. Nothing is shown unless your application sets up
logging.

## Updating the shipped listings

Maintainers can rebuild the list of securities from Yahoo Finance:

```text
uv run python packages/screener/tools/listing.py
```

Use `--region` and `--type` to rebuild only part of it, `--index-pages N` to add more US indexes,
and `--help` for the choices. It needs the network and takes several minutes. Review and commit the
changes; don't edit the generated files by hand.

## More

- [Python guide](docs/guides/python.md)
- [Architecture](docs/architecture.md)
- [Development](docs/development.md)
- [Changelog](CHANGELOG.md)

Licensed under Apache-2.0.
