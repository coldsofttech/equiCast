# Python guide

`equicast-integrations` reads the positions and trades in a CSV file: your own, or a Trading 212
export. Pick a reader, or let the package pick one from the header, and get back what it understood.

```python
from io import BytesIO

from equicast_integrations import PROVIDERS, detect_provider

content = b"ticker,no_of_shares,average_price,currency\nVOD.L,500,72.5,GBX\nTSLA,0,200,USD\n"

name = detect_provider(content)  # "average_price"
result = PROVIDERS[name].parse(BytesIO(content))

for row in result.rows:
    print(row.ticker, row.no_of_shares, row.currency)  # VOD.L 500.0 GBp
for bad in result.invalid_rows:
    print(bad.row_number, bad.ticker, bad.reason)  # 3 TSLA no_of_shares must be above 0, got '0'
```

## Installation

`equicast-integrations` needs Python 3.11.5 or newer. Inside the equiCast workspace, `uv sync` from
the repository root installs it. It is not published to PyPI. Outside the workspace, install it from
GitHub:

```bash
pip install "equicast-integrations @ git+https://github.com/coldsofttech/equiCast.git#subdirectory=packages/integrations"
```

## Readers

| Name | Function | File | Rows |
| --- | --- | --- | --- |
| `average_price` | `parse_average_price_csv` | One line per holding | `AveragePriceRow` |
| `trades` | `parse_trades_csv` | One line per trade | `TradeRow` |
| `trading212` | `parse_trading212` | Trading 212 History export | `TradeRow` |

Open files in binary mode. Files must be UTF-8, with or without a byte order mark.
`detect_provider` returns `average_price` when no other reader fits.

## File formats

### Positions

Required: `ticker`, `no_of_shares`, `average_price`. Optional: `currency`.

### Trades

Required: `date` (`YYYY-MM-DD`), `ticker`, `type` (`BUY` or `SELL`), `no_of_shares`,
`price_native`.

Optional: `currency`, `fx_rate` (from the instrument's currency to yours), `sdrt`, `fx_fee`,
`external_id`, `isin`.

### Trading 212

In Trading 212, open History and choose Export, with Orders included. Buys and sells are read. The
exchange rate is turned round, so `fx_rate` goes from the instrument's currency to yours.

## Results

| `ParseResult` field | Holds |
| --- | --- |
| `rows` | The positions or trades read |
| `invalid_rows` | Rows that could not be used, with the row number and reason |
| `skipped` | How many rows were not trades, by action (Trading 212) |
| `corporate_actions` | Splits, spin-offs, mergers and similar, which you need to apply yourself |

Each trade has a `dedup_key`. Keep it, and skip a trade whose key you already have, to import
overlapping files safely.

## Errors

A file that is not UTF-8 or is missing a required column raises `ImportParseError`, which is also a
`ValueError`.

```python
from io import BytesIO

from equicast_integrations import ImportParseError, parse_trades_csv

try:
    parse_trades_csv(BytesIO(b"ticker\n"))
except ImportParseError as error:
    print(error)  # missing required column(s): date, type, no_of_shares, price_native
```
