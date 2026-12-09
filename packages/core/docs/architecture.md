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
    E -.re-exports.-> M[equicast-market]
    E -.re-exports.-> X[equicast-metrics]
    E -.re-exports.-> R[equicast-screener]
    S -->|import files| I[equicast-integrations]
    S -->|prices, search| M
    S -->|growth, risk| X
```

| Package | What core takes from it |
|---|---|
| [`equicast-market`](../../market/docs/architecture.md) | Quotes, history, ISINs and search behind `equicast.market` and `MarketSearch` |
| [`equicast-metrics`](../../metrics/docs/architecture.md) | Growth and risk measures behind `equicast.metrics` and valuation |
| [`equicast-screener`](../../screener/docs/architecture.md) | The local securities screen behind `equicast.screener` |
| [`equicast-integrations`](../../integrations/docs/architecture.md) | Reading broker files for `equicast.imports` |

Core depends on all four; none of them depends on core. Names without a leading underscore are
public; every internal module, function and constant starts with one. The public surface is
`__all__` in `equicast/__init__.py`. Public names load on first use (`_lazy.py`), so
`import equicast` stays cheap. Runtime dependencies are SQLAlchemy, Alembic and the four packages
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
  market/ metrics/ screener/
                    re-exports of the matching packages
  templates/        files shipped for users to download
```

## Who owns what

Core adds no market data, no metrics maths and no broker parsing of its own.

- **Market data and search**: from `equicast-market`. Core passes the user's settings and ISIN and
  ticker mappings; the provider does the fetching.
- **Valuation and allocation**: core combines holdings with prices and, where needed, the measures
  from `equicast-metrics`.
- **Screening**: `equicast.screener` re-exports `equicast-screener`, which keeps its own database.
  That file is separate from the user's data file.
- **Imports**: `equicast-integrations` parses a file into trades or positions; core resolves each
  to a holding, shows a preview and writes the transactions, skipping duplicates.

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

## Logging

The package logs to the `equicast.core` logger and attaches only a `NullHandler`, so it stays quiet
until the application calls `setup_logging` or configures logging itself.

## Python versions

The package supports Python 3.11.5 to 3.15 and avoids syntax newer than 3.11.

## Tests

Tests live in `packages/core/tests`: `unit/` follows the source layout and runs by default;
`integration/` goes through the public names, including `test_installed_package.py`.
`scripts/wheel_smoke.py` checks a built wheel.

## Packaging

Built with setuptools from `packages/core/pyproject.toml`. The version lives in one place,
`__version__` in `equicast/__init__.py`. With `PYD_BUILD=1` the package is compiled by Nuitka into
one extension module, with type stubs shipped beside it. Changes are recorded in the
[changelog](../CHANGELOG.md).
