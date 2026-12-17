# Choices

The fixed lists a form offers, from `equicast.choices`. Each list has a matching `*_CODES` tuple of
the values a call accepts.

```python
from equicast.choices import CURRENCIES, CURRENCY_CODES

for currency in CURRENCIES:
    print(currency.code, currency.name, currency.symbol)  # GBP British pound £
```

| Names | Type | Values |
|---|---|---|
| `CURRENCIES`, `CURRENCY_CODES` | `Currency(code, name, symbol)` | `GBP`, `USD`, `EUR`, `INR` |
| `TRANSACTION_TYPES`, `TRANSACTION_TYPE_CODES` | `Choice(code, name)` | `average_cost`, `per_transaction` |
| `TAX_RESIDENCIES`, `TAX_RESIDENCY_CODES` | `Choice` | `UK` |
| `INCOME_TAX_BANDS`, `INCOME_TAX_BAND_CODES` | `IncomeTaxBand(code, name, rate)` | `basic` (20), `higher` (40), `additional` (45) |
| `ACCOUNT_TYPES`, `ACCOUNT_TYPE_CODES` | `Choice` | `ISA`, `GIA`, `SIPP`, `LISA`, `JISA` |
| `NEWS_DAYS`, `NEWS_DAY_VALUES` | `NewsWindow(days, name)` | 7, 14, 30, 60, 90 |
| `PRICE_PERIODS`, `PRICE_PERIOD_CODES` | `Choice` | `1D`, `1W`, `1M`, `3M`, `6M`, `YTD`, `1Y`, `2Y`, `3Y`, `5Y`, `10Y`, `MAX` |
| `PAGE_SIZES` | `tuple[int, ...]` | 5, 10, 25, 50, 100 (rows per page) |
| `MARKET_PROVIDERS` | `tuple[str, ...]` | `yahoo_finance` |
| `MIN_LIVE_REFRESH_MINUTES`, `MAX_LIVE_REFRESH_MINUTES` | `int` | 1 and 60 |

`Currency`, `Choice`, `IncomeTaxBand` and `NewsWindow` live in `equicast.models.settings`.

Other values:

| Name | Value |
|---|---|
| `equicast.users.MIN_PASSWORD_LENGTH` | 8 |
| `equicast.users.QUESTION_SETS` | 3 sets of security questions |
| `equicast.imports.MAX_FILE_BYTES`, `MAX_ROWS` | The limits of an import file |
| `equicast.imports.OPENING_DATE` | `"0001-01-01"` |
| `equicast.LOG_LEVELS`, `DEFAULT_LOG_LEVEL` | The log levels and the default |
