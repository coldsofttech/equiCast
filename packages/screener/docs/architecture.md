# Architecture

How the `equicast_screener` package is put together. For using it, see the
[Python guide](guides/python.md).

## Overview

`equicast-screener` keeps a local SQLite copy of figures for every known security. One object fills
it from a data vendor, another reads it. The package never calls a vendor by name: the application
passes in the functions that fetch the data, usually the methods of an `equicast-market` provider.

```mermaid
flowchart LR
    V[vendor functions] -->|snapshots, history, websites| Y[ScreenerSync]
    L[shipped listings] --> Y
    Y -->|writes| S[ScreenerStore]
    S <--> D[(SQLite file)]
    A[application] -->|screens and searches| S
    A -->|start, stop, status| Y
```

Names without a leading underscore are public; every internal module, function and constant starts
with one. The public surface is `__all__` in `equicast_screener/__init__.py`. Public names load on
first use, so `import equicast_screener` stays cheap. Runtime dependencies are SQLAlchemy, Alembic,
`equicast-market` and `equicast-metrics`.

## Modules

```text
packages/screener/src/equicast_screener/
  __init__.py       the public names, loaded on first use
  _models/          the frozen dataclasses callers pass in and get back
  _store/           ScreenerStore: _facade/ (its methods), _read/, _write/ and _rules/
  _sync/            ScreenerSync: _facade/ (running a refresh), scheduling, lookups and pauses
  _db/              the database file, its SQLAlchemy tables and Alembic migrations
  _listings/        the shipped securities, one folder per region, and the code that reads them
  _config/          settings read from sync.screener.toml
  _currencies.py    exchange rates and minor units such as pence
  _duplicates.py    finding one company listed on several exchanges
  _scope.py         scope defaults and download estimates
  _errors.py        the errors the package raises
  _logs.py          the package logger, with only a NullHandler
```

## A refresh

A refresh runs in two steps and can stop at any point.

1. **Prices.** The store is matched to the listings. Securities with no figures, or old ones, are
   fetched in batches and saved after each batch. Market caps are then converted to US dollars and
   duplicate listings marked.
2. **Lookups.** For each security in scope: website, fund facts, and growth, volatility and weekly
   closes from its price history. This step runs only for the functions the application passed in.

Rules it keeps:

- Only one refresh runs at a time in a `ScreenerSync`, and only one downloads at a time in a
  process, because they share an IP address.
- When the vendor limits requests, every request pauses, for longer each time. The price step gives
  up once the waits run out; lookups keep waiting until stopped.
- Lookups that fail are skipped. After many failures in a row the step ends and the rest are tried
  at the next refresh.
- If the database file is deleted while a refresh runs, it starts again from the prices.

## The database

The file is created and migrated on first use. It uses write-ahead logging and incremental vacuum,
and holds two tables: `instruments` and `meta` (settings and timestamps). Everything in it can be
fetched again, so a deleted file, or one from before Alembic, is made afresh.

## Duplicate listings

Stocks with the same name and about the same market cap are treated as one company. When they are
on more than one exchange, the listing that trades the most dollars a day is the main one and the
others are hidden unless a screen sets `include_duplicates`.

## Settings

Defaults live in `_config/sync.screener.toml`: batch size, refresh mode, rate limit waits, how long
each kind of figure stays fresh, page limits, market cap checks and scope rules.

## Errors

| Error | When |
|---|---|
| `ScreenerError` | Base of every error the package raises |
| `ScreenerInputError` | A screen or setting that isn't offered. Also a `ValueError`. |
| `InvalidTypeError`, `InvalidSortError`, `InvalidPageError`, `InvalidRangeError` | A bad screen |
| `InvalidRefreshModeError`, `InvalidThreadsError`, `InvalidScopeError` | A bad setting or scope |
| `ScreenerDatabaseError` | The data can't be opened, migrated, read or written |

## Logging

The package logs to the `equicast.screener` logger and attaches only a `NullHandler`, so it stays
quiet until the application chooses where records go.

## Python versions

The package supports Python 3.11.5 to 3.15 and avoids syntax newer than 3.11.

## Tests

Tests live in `packages/screener/tests`: `unit/` runs by default and `integration/` holds
end-to-end tests through the public names. `scripts/wheel_smoke.py` checks a built wheel.

## Packaging

Built with setuptools from `packages/screener/pyproject.toml`. The version lives in one place,
`__version__` in `equicast_screener/__init__.py`. Changes are recorded in the
[changelog](../CHANGELOG.md).
