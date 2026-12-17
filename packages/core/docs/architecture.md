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
    S -->|lists, symbols| W[equicast.watchlists]
    W --> D
    S -->|targets, progress| G[equicast.goals]
    G --> D
    W -.->|stored charts| R
    W -.->|bulk quotes| M
    W -.->|watched symbols join the refresh| R
```

A dashed line is a link the application makes: `equicast.watchlists` is handed the charts and quotes,
and the application adds the watched symbols to the Screener's refresh scope. The Screener never
reads watchlists itself.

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
  market/_db, _store, _sync  the shared market database and its background sync, see [Market database](market.md)
  metrics/          growth and risk measures: CAGR, volatility, Sharpe ratio, drawdown, pressure
  watchlists/       followed instruments: lists, symbols and their latest figures
  goals/            targets funded by accounts and pies, and their progress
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
- **Watchlists**: the lists and symbols are in the user's data file. Prices come from bulk quotes,
  and charts from the Screener's database. See [Watchlists](guides/python/watchlists.md).
- **Goals**: targets and their funding shares are in the user's data file. Progress is worked out
  from the accounts and pies at the prices the application supplies. See
  [Goals](guides/python/goals.md).
- **Imports**: `equicast.integrations` parses a file into trades or positions; core resolves each
  to a holding, shows a preview and writes the transactions, skipping duplicates.

## Integrations

`equicast.integrations` reads positions and trades from exported files. See
[Integrations](integrations.md).

## Community lists

`equicast.community` holds the lists that anyone can add to without a release. See
[Community lists](community.md).

## The database

One SQLite file per user, created and migrated on first use. Tables, queries and migrations live
under `_db/`; callers get `equicast.errors` subclasses and `DatabaseError`, never SQLAlchemy
errors. Passwords are hashed and a recovery phrase can be set; both live in `_security/`.

## Market database

`market.db` holds vendor data once, for every user on the machine, and a background sync keeps it
fresh so screens never wait on the vendor. See [Market database](market.md).

## Settings

Defaults live in `_config/*.core.toml`, one file per area (accounts, holdings, imports, ISINs,
logging, market, paths, pies, preferences, tickers, users, watchlists). Each setting is read once, in one place.

## Errors

Every error derives from `EquiCastError`; see `equicast/errors/` for the full list. The groups are
not-found errors (`NotFoundError`), already-exists errors (`AlreadyExistsError`),
authentication errors (`AuthenticationError`), `ValidationError` and `DatabaseError`. Errors from
the other packages keep their own base classes.

## Screener

`equicast.screener` keeps a local copy of figures for every known security. See
[Screener](screener.md).

## Logging

The package logs to the `equicast.core` logger and attaches only a `NullHandler`, so it stays quiet
until the application calls `setup_logging` or configures logging itself.

## Python versions

The package supports Python 3.14 and newer.

## Tests

Tests live in `packages/core/tests`: `unit/` follows the source layout and runs by default;
`integration/` goes through the public names (`test_integrations_*.py` cover the readers), including `test_installed_package.py`.
`scripts/wheel_smoke.py` checks a built wheel.

## Packaging

Built with setuptools from `packages/core/pyproject.toml`. The version lives in one place,
`__version__` in `equicast/__init__.py`. With `PYD_BUILD=1` the package is compiled by Nuitka into
one extension module, with type stubs shipped beside it. Changes are recorded in the
[changelog](../CHANGELOG.md).
