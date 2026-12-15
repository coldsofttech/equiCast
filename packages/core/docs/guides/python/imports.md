# Importing files

`session.imports` reads a broker or spreadsheet file, shows what importing it would do, and only
then writes it. The readers themselves are in
[equicast.integrations](integrations.md).

```python
from pathlib import Path

content = Path("history.csv").read_bytes()
preview = session.imports.preview(isa.id, "trading212", content)

for item in preview.instruments:  # broker tickers and the symbols they map to
    print(item.source_ticker, item.symbol, item.match, item.candidates)

preview = session.imports.remap(preview.import_id, {"VWRL": "VWRL.L"})
result = session.imports.commit(preview.import_id)
print(result.trades_added, result.duplicates_skipped, result.unresolved)
```

## Methods

| Method | Returns |
|---|---|
| `preview(account_id, source, content, search=None, rate=None, rate_on=None, progress=None)` | `ImportPreview` |
| `remap(import_id, mappings, destinations=None)` | `ImportPreview` |
| `commit(import_id, tickers=None, describe=None, mappings=None, destinations=None)` | `ImportResult` |
| `runs(sort="created_at", descending=True, limit=..., offset=0)` | `(list[dict], total)` |
| `run_holdings(run_id)` | `list[dict]`: the holdings a run wrote |
| `run_trades(run_id)` | `list[dict]`: the trades a run wrote |

- `source` is a reader name: `"average_price"`, `"trades"` or `"trading212"`. `detect_provider(content)`
  picks one from a file's header.
- `search(isin)` returns candidates for an ISIN, so tickers can be mapped. Each is a symbol, or an
  object with `symbol`, `name`, `instrument_type` and `exchange`, such as an `Instrument` from
  [`MarketSearch.quick_search`](market.md#marketsearch). Up to 8 lookups run at once, so `search`
  must be safe to call from several threads. A failing lookup never fails the import.
- `progress(stage, done, total)` is called before each lookup is counted. `stage` is `"rates"` (the
  trade-date rates `rate_on` fetches) or `"tickers"`. If it raises, the preview stops.
- `rate(from, to)` and `rate_on(from, to, date)` give exchange rates, used for trades in another
  currency.
- `mappings` maps a broker ticker to a symbol; `destinations` maps a broker ticker to a pie id.
- `tickers` limits a commit to some broker tickers; `describe(symbol)` returns
  `(name, exchange, instrument_type, website)` for a new holding, or `None`. It is not asked about a
  symbol the preview's `search` already named, and that holding is saved without a website.
- `runs` sorts by `created_at`, `account_id`, `holdings_count`, `trades_count` or `total_value`.

A preview expires, after which `commit` raises `UnknownImportError`. Importing a file into an
account again raises `DuplicateImportError` once all its tickers have been imported. A file over
`MAX_FILE_BYTES` or `MAX_ROWS` raises `ValidationError`.

## How an import behaves

- A positions file is refused for a user who tracks every transaction, as it has no trades to keep.
- A ticker you already hold is added to, never replaced.
- Trades are replayed by date. A sell larger than the quantity held on its date is rejected.
- A trade already recorded is skipped, so overlapping exports are safe. With average cost, import
  the oldest file first.
- Trading 212 tickers are matched from your saved mapping, then the ISIN, then a guess from the
  ticker and currency. An instrument with no symbol is left out. Other files' tickers are used as
  they are, unless you saved a mapping.
- Importing only some tickers of a file leaves the rest available to import later.
- Splits, mergers and similar are reported, not applied.

## ImportPreview

| Field | Meaning |
|---|---|
| `import_id` | Pass to `remap` and `commit` |
| `account_id`, `source` | Where it goes and which reader |
| `kind` | `"positions"` for an average-price file, `"trades"` for a trades file |
| `positions` | `list[PlannedPosition]`, what each position becomes |
| `invalid_rows` | Rows that could not be read, or a sell that cannot be covered |
| `trades`, `duplicates` | Trades to add, and trades already recorded |
| `instruments` | `list[ImportInstrument]`: broker ticker, ISIN, currency, chosen `symbol`, `match`, `candidates`, `rows`, `name`, `instrument_type`, `exchange` (the last three are empty unless `search` described the symbol, and after `remap` changes it) |
| `skipped` | Count of rows that are not trades, by action |
| `corporate_actions` | Splits and the like on an imported instrument |
| `notes` | What the file will do that the user might not expect |
| `already_imported` | Tickers imported from this file before, which are left out |
| `pies` | `(id, name)` of the account's pies an instrument can go into |

## PlannedPosition

`ticker`, `add_quantity`, `add_average_price` (what the file adds), `quantity`, `average_price`
(what the position becomes), `existing` (the account already held it), `currency`, `pie_id`,
`fx_rate`, `original_price`.

## ImportResult

`positions` (the positions set), `trades_added`, `duplicates_skipped`, `rejected` (invalid rows)
and `unresolved` (broker tickers with no symbol, so not imported).

## Other names in equicast.imports

| Name | What it is |
|---|---|
| `MAX_FILE_BYTES`, `MAX_ROWS` | The size and row limits of a file |
| `OPENING_DATE` | `"0001-01-01"`, the date of a position's opening balance |
| `LedgerEntry`, `TradePlan` | Internal planning types, exposed for tests and tools |
| `cost_price(...)`, `split_currency(code)` | Cost with fees; splits a minor unit such as `GBp` into `("GBP", 100)` |
| `PROVIDERS`, `detect_provider`, `parse_average_price_csv`, `parse_trades_csv`, `parse_trading212`, `TradeRow`, `AveragePriceRow`, `InvalidRow`, `ParseResult`, `CorporateAction`, `ImportProvider`, `ImportParseError` | From `equicast-integrations` |
