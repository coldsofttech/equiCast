# Architecture

How the `equicast_market` package is put together. For using it, see the
[Python guide](guides/python.md).

## Overview

`equicast-market` is a library. It takes typed settings, returns plain frozen models and raises
meaningful exceptions. It never exits the process, and the rest of equiCast depends on its
`MarketDataProvider` interface, never on a vendor.

```mermaid
flowchart LR
    App[equiCast app] -->|asks| C[CachedProvider]
    C -->|miss| Y[Yahoo provider]
    C <-->|hit| D[(Disk cache)]
    Y -->|paced, retried| V[Yahoo Finance]
```

`create_provider` builds this chain: a vendor provider wrapped in a `CachedProvider` that keeps
answers on disk. Callers only ever see the interface.

Names without a leading underscore are public; every internal module, class, function and constant
starts with one. The public surface is the names in `equicast_market/__init__.py` (`__all__`), plus:

| Import from | Names |
|---|---|
| `equicast_market.providers` | `Provider`, `create_provider` |
| `equicast_market.config` | `CacheTtls` |
| `equicast_market.cache` | `CachedProvider` |
| `equicast_market.images` | `fetch_news_image` |
| `equicast_market.families.fund` | `set_extra`, `fund_family_website` |
| `equicast_market.families.index` | `set_extra`, `index_provider_website` |
| `equicast_market.providers.yfinance.snapshots` | `snapshot_from_quote` |

Public names load lazily where possible, so `import equicast_market` stays cheap. The package has no runtime dependencies of its own. The vendor and the disk cache come
in through the `yfinance` and `cache` extras.

## Modules

```text
packages/market/src/equicast_market/
  __init__.py      the public names: the models, MarketDataProvider and the two errors
  _provider.py     MarketDataProvider, the interface every vendor answers
  _errors.py       MarketDataError and RateLimitError
  _models/         frozen result types: quotes, bars, dividends, news, profiles, events and the rest
  providers/       create_provider, the Provider enum and the vendor implementations
    yfinance/      _YahooProvider, one small module per kind of lookup
  cache/           CachedProvider: a disk cache around any provider
    _cache.py      CachedProvider and the calls it answers
    _lookup.py     the shared look-up-or-fetch steps and the cache version
    _store.py      _DiskStore and the compression of large values
  config/          settings read from vendor.market.toml and yfinance.market.toml, and CacheTtls
  families/        websites for fund families and index providers Yahoo gives none for
  images.py        fetch_news_image, which fetches news thumbnails
  _icons.py        fetches a company icon from its website's domain
  _hosts.py        the hosts thumbnails may be fetched from, learned from the news itself
  _values.py       coerces loosely typed vendor values into clean ones
  _logs.py         the package logger, with only a NullHandler
```

## The provider interface

`MarketDataProvider` is a `Protocol`: any object with the right methods is a provider, so a new
vendor needs no base class and the cache can wrap any of them. Every method documents the same
contract:

- An unknown symbol gives `None` or an empty list.
- A vendor that can't be reached or returns unusable data raises `MarketDataError`.
- Lists run from oldest to newest.

## Yahoo Finance

`providers/yfinance/_provider.py` holds `_YahooProvider`. Each kind of lookup lives in its own module
(`_quote`, `_history`, `_intraday`, `_dividends`, `_news`, `_events`, `_profile`, `_fundamentals`,
`_details`, `_search`, `snapshots`, `_market_state`), and `_bulk.py` holds the light lookups the
Screener uses to fill its table.

What every call except the Screener's bulk lookups and icons passes through:

1. **One at a time.** Yahoo drops connections when several requests for one page arrive together,
   so a shared lock lets one request through at a time.
2. **Paced.** Requests start at least `min_interval_seconds` apart.
3. **Retried.** A failed request is retried with exponential backoff and jitter, up to
   `max_retries`, before the error is passed on.
4. **Translated.** `_limits.py` recognises when Yahoo is refusing requests and raises
   `RateLimitError`. Any other failure becomes a `MarketDataError`, so a vendor exception never
   reaches the caller.
5. **Cleaned.** `_values.py` turns the loosely typed values Yahoo returns into floats, strings and
   `None`, so a figure the vendor doesn't report is `None` and never zero.

The result is built into a frozen model from `_models/`.

The pacing lives in `_pacing.py`. The bulk lookups (`website`, `fund_facts` and `recent_history`,
grouped in `_screener.py`) skip steps 1 to 3 because the Screener runs many at once. They have their
own shorter retry and never retry a rate limit.

## The cache

`CachedProvider` wraps any provider and keeps answers in the folder passed to `create_provider`.
Each kind of answer has its own time to live from `CacheTtls` (one day for most, 15 minutes for
news, one minute for market open). Answers survive restarts. Latest prices, snapshots, intraday
bars, websites, fund facts and recent history always go to the vendor. Values of 1 KB or more are
compressed, and `_DiskStore` opens the cache only for the length of each call. Bump `_CACHE_VERSION`
in `_lookup.py` when the shape of a cached model changes. The cache needs the `cache` extra.

## Icons, thumbnails and websites

- **Icons** (`_icons.py`) are fetched from a favicon service by the company's domain, up to a size
  limit.
- **Thumbnails** (`images.py`) are fetched only from hosts the package has seen in a vendor's news
  (`_hosts.py`, saved in `news.json` in the user's local app data), plus a small default list, and only
  over `https` from public addresses. They are also size-limited.
- **Websites** for ETFs and indexes, which Yahoo gives none for, come from the tables in
  `families/`.

## Settings

Defaults live in `config/vendor.market.toml` and `config/yfinance.market.toml` and are loaded once by `config/_settings.py`: request
timeout, pacing and retry numbers, the icon and image size limits, and the cache times. Settings
are read-only after loading.

## Errors

| Error | When |
|---|---|
| `MarketDataError` | The vendor can't be reached or returns unusable data |
| `RateLimitError` | The vendor is refusing requests for now. A kind of `MarketDataError`. |
| `ImportError` | At `create_provider`, when the provider's extra isn't installed |

## Logging

The package logs through the standard `logging` module and attaches only a `NullHandler`, so it
stays quiet until the application chooses where records go.

## Python versions

The package supports Python 3.11.5 to 3.15 and avoids syntax newer than 3.11.

## Tests

Tests live in `packages/market/tests`: `unit/` runs by default and `integration/` holds slower
end-to-end tests. `scripts/wheel_smoke.py` checks a built wheel.

## Packaging

Built with setuptools from `packages/market/pyproject.toml`. The version lives in one place,
`__version__` in `equicast_market/__init__.py`. Changes are recorded in the
[changelog](../CHANGELOG.md).
