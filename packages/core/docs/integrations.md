# Integrations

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
  _config/       settings read from integrations.toml
```

- A file that is not UTF-8 or lacks a required column raises `ImportParseError` (also a
  `ValueError`).
- A row that can't be used becomes an `InvalidRow` and never stops the file.
- Blank rows are ignored. Row numbers count the header as row 1.
- Column names are matched without regard to case or surrounding spaces.
- Every `TradeRow` has a `dedup_key`, so the same trade in overlapping files counts once. It is the
  file's own id (`id:` for the generic CSV, `t212:` for Trading 212) or, without one, a hash of the
  trade. Changing either format would break duplicate detection for trades already imported.
- Settings live in `_config/`: `integrations.toml`: `[currency_aliases]` (broker spellings of currencies) shared by every reader,
  and one `[<broker>.*]` section per broker, such as `[trading212.*]` (order types, corporate action
  words and column names). It is read on first use.
