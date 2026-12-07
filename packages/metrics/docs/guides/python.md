# Python guide

`equicast-metrics` calculates growth and risk figures from a price history. Create a figure with the
settings you want, then call `calculate` with your data.

```python
from datetime import date, timedelta

from equicast_market import PriceBar
from equicast_metrics import CAGR, MaxDrawdown

bars = [
    PriceBar(
        date(2024, 1, 1) + timedelta(days=i),
        100 + i / 10,
        101 + i / 10,
        99 + i / 10,
        100 + i / 10,
        1_000,
    )
    for i in range(800)
]

print(CAGR(2).calculate(bars))
print(MaxDrawdown().calculate(bars))
```

In an application the bars usually come from an `equicast-market` provider, for example
`provider.history("MSFT")`. They must run from oldest to newest.

## Installation

`equicast-metrics` needs Python 3.11.5 or newer. Inside the equiCast workspace, `uv sync` from the
repository root installs it. It is not published to PyPI. Outside the workspace, install
`equicast-market` and then the metrics from GitHub:

```bash
pip install "equicast-market @ git+https://github.com/coldsofttech/equiCast.git#subdirectory=packages/market"
pip install "equicast-metrics @ git+https://github.com/coldsofttech/equiCast.git#subdirectory=packages/metrics"
```

## Figures

Periods are whole years counted back from the latest bar. Results are fractions: 0.245 is 24.5%.

| Figure | Settings (default) | Result | `None` when |
| --- | --- | --- | --- |
| `CAGR` | `years` (required) | Compound annual growth | The history is too short, or the start price isn't positive |
| `AnnualizedVolatility` | `years` (1) | Annualised volatility | There are fewer than two daily returns |
| `SharpeRatio` | `years` (1), `risk_free_rate` (0.0, annual) | Annualised Sharpe ratio | There are fewer than two daily returns, or no variation |
| `MaxDrawdown` | `years` (1) | Largest fall from a peak, zero or negative | There are no bars |
| `TrailingRange` | `years` (1) | `(low, high)` | There are no bars |
| `BuySellPressure` | `years` (1) | `(buyers, sellers)`, adding up to 1 | Fewer than half the days report volume, or there is no pressure either way |
| `DividendFrequency` | none | `"Monthly"`, `"Quarterly"`, `"Semi-annual"` or `"Annual"` | There were no payments |

`BuySellPressure` is a rough sentiment signal based on where each day closes within its range, not
real order counts.

`DividendFrequency` takes the number of payments in the last year instead of bars: 10 or more is
monthly, 3 to 9 quarterly, 2 semi-annual and 1 annual.

```python
from equicast_metrics import DividendFrequency

DividendFrequency().calculate(4)  # "Quarterly"
```

## Constants

| Name | Value | Meaning |
| --- | --- | --- |
| `CAGR_YEARS` | `(1, 2, 3, 5, 10)` | The periods equiCast shows growth over |
| `PRESSURE_YEARS` | `1` | The default buy and sell pressure period |
| `TRADING_DAYS_PER_YEAR` | `252` | Used to annualise volatility and the Sharpe ratio |

## Errors

A period below one year or a negative payment count raises `MetricsInputError`. It is both a
`MetricsError` and a `ValueError`.

```python
from equicast_metrics import CAGR, MetricsError

try:
    CAGR(0)
except MetricsError as error:
    print(error)  # years must be at least 1, got 0
```

## Logging

The package logs through Python's standard `logging` under the `equicast.metrics` name and stays
quiet unless your application turns logging on.
