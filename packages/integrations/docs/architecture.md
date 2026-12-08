# Architecture

How the `equicast_integrations` package is put together. For using it, see the
[Python guide](guides/python.md).

## Overview

`equicast-integrations` is a library of file readers. Each takes an open file and returns a
`ParseResult`. It has no runtime dependencies, does no network access and no disk access beyond
reading its own settings, and it never exits the process.

```mermaid
flowchart LR
    F[Exported file] -->|bytes| D[detect_provider]
    D -->|provider name| R[PROVIDERS reader]
    F -->|open file| R
    R -->|ParseResult| A[equiCast app]
```

Names without a leading underscore are public; every internal module and package starts with one.
The public surface is `__all__` in `equicast_integrations/__init__.py`. Public names load on first
use, so `import equicast_integrations` stays cheap.

## Modules

```text
packages/integrations/src/equicast_integrations/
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

## Reading rules

- A file that is not UTF-8 or lacks a required column raises `ImportParseError`.
- A row that can't be used becomes an `InvalidRow` and never stops the file.
- Blank rows are ignored. Row numbers count the header as row 1.
- Column names are matched without regard to case or surrounding spaces.

## Duplicate keys

Every `TradeRow` has a `dedup_key`, so the same trade in overlapping files counts once. It is the
file's own id (`id:` for the generic CSV, `t212:` for Trading 212) or, without one, a hash of the
trade. Changing either format would break duplicate detection for trades already imported.

## Settings

| File in `_config/` | Holds |
| --- | --- |
| `common.integrations.toml` | Broker spellings of currencies |
| `trading212.integrations.toml` | Order types, corporate action words and column names |

Each file is read on first use. The compiled wheel ships them beside the binary.

## Errors

| Error | When |
| --- | --- |
| `ImportParseError` | The file can't be read as this kind of import. Also a `ValueError`. |

## Python versions

The package supports Python 3.11.5 to 3.15 and avoids syntax newer than 3.11.

## Tests

Tests live in `packages/integrations/tests`: `unit/` runs by default, `integration/` holds
end-to-end tests through the public names, and `fixtures/` holds made-up sample files.
`scripts/wheel_smoke.py` checks a built wheel.

## Packaging

Built with setuptools from `packages/integrations/pyproject.toml`. The version lives in one place,
`__version__` in `equicast_integrations/__init__.py`. Changes are recorded in the
[changelog](../CHANGELOG.md).
