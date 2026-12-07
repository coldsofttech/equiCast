# Architecture

How the `equicast_metrics` package is put together. For using it, see the
[Python guide](guides/python.md).

## Overview

`equicast-metrics` is a library of calculations. Each figure takes data you already have, usually a
list of `PriceBar` from `equicast-market`, and returns a number, a pair or a name. It does no
network or disk access beyond reading its own settings, and it never exits the process.

```mermaid
flowchart LR
    P[equicast-market provider] -->|PriceBar list| A[equiCast app]
    A -->|bars| M[Metric.calculate]
    M -->|figure or None| A
```

Names without a leading underscore are public; every internal module, function and constant starts
with one. The public surface is `__all__` in `equicast_metrics/__init__.py`. Public names load on
first use, so `import equicast_metrics` stays cheap. The only runtime dependency is
`equicast-market`, for the `PriceBar` type.

## Modules

```text
packages/metrics/src/equicast_metrics/
  __init__.py                 the public names, loaded on first use
  _models/                    Metric, the base class of every figure
  _cagr.py                    CAGR
  _annualized_volatility.py   AnnualizedVolatility
  _sharpe_ratio.py            SharpeRatio
  _max_drawdown.py            MaxDrawdown
  _trailing_range.py          TrailingRange
  _buy_sell_pressure.py       BuySellPressure
  _dividend_frequency.py      DividendFrequency
  _helpers/                   trailing windows, daily returns and the check on years
  _config/                    settings read from figures.metrics.toml
  _errors.py                  MetricsError and MetricsInputError
  _logs.py                    the package logger, with only a NullHandler
```

## Figures

Every figure is a frozen dataclass that extends `Metric`. Settings go in the constructor and the
data goes to `calculate`, so one instance can be reused on any number of histories. The rules they
share:

- Bars are ordered from oldest to newest, and are not changed.
- A period is a whole number of years of at least one, counted back from the latest bar. 29 February
  moves to 28 February in a year without one.
- Fractions are returned, not percentages.
- A figure that can't be measured is `None`, never zero.

## Settings

Defaults live in `_config/figures.metrics.toml` and are loaded once by `_config/_settings.py`: the
default period, the CAGR periods, the trading days in a year, the buy and sell pressure period and
volume threshold, and the dividend frequency cut-offs.

## Errors

| Error | When |
|---|---|
| `MetricsError` | Base of every error the package raises |
| `MetricsInputError` | A period below one year or a negative payment count. Also a `ValueError`. |

## Logging

The package logs to the `equicast.metrics` logger and attaches only a `NullHandler`, so it stays
quiet until the application chooses where records go.

## Python versions

The package supports Python 3.11.5 to 3.15 and avoids syntax newer than 3.11.

## Tests

Tests live in `packages/metrics/tests`: `unit/` runs by default and `integration/` holds end-to-end
tests through the public names. `scripts/wheel_smoke.py` checks a built wheel.

## Packaging

Built with setuptools from `packages/metrics/pyproject.toml`. The version lives in one place,
`__version__` in `equicast_metrics/__init__.py`. Changes are recorded in the
[changelog](../CHANGELOG.md).
