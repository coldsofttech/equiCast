# Architecture

How the `equicast` package is put together. For using it, see the [Python guide](guides/python.md).

## Overview

`equicast` is the application core. It owns everything about a person's own data: users, investment
accounts, pies, holdings, transactions and imports, all kept in one local SQLite file per user. For
everything else it builds on the other packages in this repository, and re-exports their public
names so an application imports from one place.

```mermaid
flowchart TB
    A[application] --> E[EquiCast client]
    E --> S[Session]
    S --> D[(SQLite file)]
    S -->|screens, search| R[equicast.screener]
    R --> RD[(SQLite)]
    S -->|import files| I[equicast.integrations]
    S -->|prices, search| M[equicast.market]
    M --> MC[Cache provider]
    S -->|growth, risk| X[equicast.metrics]
```

Names without a leading underscore are
public; every internal module, function and constant starts with one. The public surface is
`__all__` in `equicast/__init__.py`. Public names load on first use (`_lazy.py`), so
`import equicast` stays cheap. Runtime dependencies are SQLAlchemy, Alembic and the two packages
above.

## Modules

```text
packages/core/src/equicast/
  __init__.py       the public names, loaded on first use
  _exports.py       the table of public names and where each lives
  _lazy.py          the loader behind the lazy public names
  _client/          EquiCast and Session: the entry points, split by area
  _db/              the database file, tables, queries and Alembic migrations
  _security/        password hashing and recovery
  _config/          settings read from the *.core.toml files
  _imports/         turning broker files into previews and saved transactions
  _allocation.py    weights by sector and group, weighted rates
  _valuation.py     valuing holdings and pies
  _holdings.py, _classes.py, _isin.py, _ticker_mapping.py, _logs.py
  accounts/ users/ pies/ holdings/ transactions/ imports/ settings/ choices/ models/ errors/
                    the public names, one folder per area
  community/        shipped lists of tickers, fund families and index providers
  integrations/     readers for CSV and Trading 212 files
  market/           re-exports of the market package
  screener/         the local securities screen: store, sync, filters and its own database
  metrics/          growth and risk measures: CAGR, volatility, Sharpe ratio, drawdown, pressure
  workspace/        Workspace: one user's cache folder layout (Screener store, market cache)
  templates/        files shipped for users to download
```

## Who owns what

Core adds no market data and no broker parsing of its own.

- **Market data and search**: `equicast.market`. Core passes the user's settings and ISIN and
  ticker mappings; the provider does the fetching.
- **Valuation and allocation**: core combines holdings with prices and, where needed, the measures
  from `equicast.metrics`.
- **Screening**: `equicast.screener` keeps its own database.
  That file is separate from the user's data file.
- **Imports**: `equicast.integrations` parses a file into trades or positions; core resolves each
  to a holding, shows a preview and writes the transactions, skipping duplicates.

## Integrations

`equicast.integrations` is a set of file readers. Each takes an open file and returns a
`ParseResult`. It does no network access and no disk access beyond reading its own settings, and
it never exits the process. For using it, see the [Python guide](guides/python/integrations.md).

```mermaid
flowchart LR
    F[Exported file] -->|bytes| D[detect_provider]
    D -->|provider name| R[PROVIDERS reader]
    F -->|open file| R
    R -->|ParseResult| A[equicast.imports]
```

```text
equicast/integrations/
  __init__.py    the public names, loaded on first use
  _models.py     the rows a reader returns, and ParseResult
  _errors.py     ImportParseError
  _provider.py   ImportProvider, the description of one reader
  _registry.py   PROVIDERS and detection from the header
  _reading.py    CSV and number helpers the readers share
  _generic/      the positions and trades CSV readers
  _trading212/   the Trading 212 History export reader and its action rules
  _config/       settings read from the .integrations.toml files
```

- A file that is not UTF-8 or lacks a required column raises `ImportParseError` (also a
  `ValueError`).
- A row that can't be used becomes an `InvalidRow` and never stops the file.
- Blank rows are ignored. Row numbers count the header as row 1.
- Column names are matched without regard to case or surrounding spaces.
- Every `TradeRow` has a `dedup_key`, so the same trade in overlapping files counts once. It is the
  file's own id (`id:` for the generic CSV, `t212:` for Trading 212) or, without one, a hash of the
  trade. Changing either format would break duplicate detection for trades already imported.
- Settings live in `_config/`: `common.integrations.toml` (broker spellings of currencies) and
  `trading212.integrations.toml` (order types, corporate action words and column names). Each is
  read on first use.

## The database

One SQLite file per user, created and migrated on first use. Tables, queries and migrations live
under `_db/`; callers get `equicast.errors` subclasses and `DatabaseError`, never SQLAlchemy
errors. Passwords are hashed and a recovery phrase can be set; both live in `_security/`.

## Settings

Defaults live in `_config/*.core.toml`, one file per area (accounts, holdings, imports, ISINs,
logging, market, paths, pies, preferences, tickers, users). Each setting is read once, in one place.

## Errors

Every error derives from `EquiCastError`; see `equicast/errors/` for the full list. The groups are
not-found errors (`NotFoundError`), already-exists errors (`AlreadyExistsError`),
authentication errors (`AuthenticationError`), `ValidationError` and `DatabaseError`. Errors from
the other packages keep their own base classes.

## Screener

How `equicast.screener` is put together. For using it, see the
[Python guide](guides/python/screener.md).

`equicast.screener` keeps a local SQLite copy of figures for every known security. One object fills
it from a data vendor, another reads it. The package never calls a vendor by name: the application
passes in the functions that fetch the data, usually the methods of an `equicast.market` provider.

```mermaid
flowchart LR
    V[vendor functions] -->|snapshots, history, websites| Y[ScreenerSync]
    L[shipped listings] --> Y
    Y -->|writes| S[ScreenerStore]
    S <--> D[(SQLite file)]
    A[application] -->|screens and searches| S
    A -->|start, stop, status| Y
```

The public surface is `__all__` in `equicast/screener/__init__.py`. Public names load on
first use, so `import equicast.screener` stays cheap.

### Modules

```text
packages/core/src/equicast/screener/
  __init__.py       the public names, loaded on first use
  _models/          the frozen dataclasses callers pass in and get back
  _store/           ScreenerStore: _facade/ (its methods), _read/, _write/ and _rules/
  _sync/            ScreenerSync: _facade/ (running a refresh), scheduling, lookups and pauses
  _db/              the database file, its SQLAlchemy tables and Alembic migrations
  _listings/        the shipped securities, one folder per region, and the code that reads them
  _config/          settings read from sync.core.toml in core's config
  _currencies.py    exchange rates and minor units such as pence
  _duplicates.py    finding one company listed on several exchanges
  _scope.py         scope defaults and download estimates
  (its errors are in equicast.errors)
  _logs.py          the package logger, with only a NullHandler
```

### A refresh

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

### The database

The file is created and migrated on first use. It uses write-ahead logging and incremental vacuum,
and holds two tables: `instruments` and `meta` (settings and timestamps). Everything in it can be
fetched again, so a deleted file, or one from before Alembic, is made afresh.

### Duplicate listings

Stocks with the same name and about the same market cap are treated as one company. When they are
on more than one exchange, the listing that trades the most dollars a day is the main one and the
others are hidden unless a screen sets `include_duplicates`.

### Settings

Defaults live in `equicast/_config/sync.core.toml`: batch size, refresh mode, rate limit waits, how long
each kind of figure stays fresh, page limits, market cap checks and scope rules.

### Errors (from `equicast.errors`)

| Error | When |
|---|---|
| `ScreenerError` | Base of every error the Screener raises |
| `ScreenerInputError` | A screen or setting that isn't offered. Also a `ValueError`. |
| `InvalidTypeError`, `InvalidSortError`, `InvalidPageError`, `InvalidRangeError` | A bad screen |
| `InvalidRefreshModeError`, `InvalidThreadsError`, `InvalidScopeError` | A bad setting or scope |
| `ScreenerDatabaseError` | The data can't be opened, migrated, read or written |

The Screener logs to the `equicast.screener` logger, which has only a `NullHandler` until the
application chooses where records go. Its tests are in `tests/unit/screener` and
`tests/integration/screener`.

## Logging

The package logs to the `equicast.core` logger and attaches only a `NullHandler`, so it stays quiet
until the application calls `setup_logging` or configures logging itself.

## Python versions

The package supports Python 3.11.5 to 3.15 and avoids syntax newer than 3.11.

## Tests

Tests live in `packages/core/tests`: `unit/` follows the source layout and runs by default;
`integration/` goes through the public names (`test_integrations_*.py` cover the readers), including `test_installed_package.py`.
`scripts/wheel_smoke.py` checks a built wheel.

## Packaging

Built with setuptools from `packages/core/pyproject.toml`. The version lives in one place,
`__version__` in `equicast/__init__.py`. With `PYD_BUILD=1` the package is compiled by Nuitka into
one extension module, with type stubs shipped beside it. Changes are recorded in the
[changelog](../CHANGELOG.md).
