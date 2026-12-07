# equicast-metrics

The figures equiCast calculates from a price history: compound annual growth (CAGR), buy and sell
pressure, volatility, the Sharpe ratio, the largest drawdown and the trailing price range. They work on
the `PriceBar` lists from `equicast-market`, so they need no network and no account.

## What it does

- **Growth**: compound annual growth (CAGR) over any number of whole years.
- **Risk**: annualised volatility, the Sharpe ratio and the largest drawdown.
- **Price range**: the lowest and highest price over the trailing period.
- **Buy and sell pressure**: the share of trading volume that leaned towards buyers or sellers, as
  a rough sentiment signal rather than real order counts.
- **Dividend rhythm**: names how often a dividend is paid (monthly, quarterly, semi-annual or annual).
- **Honest gaps**: when a history is too short or has nothing to measure, a figure is `None`
  instead of a made-up number.

## Install

The metrics are part of the equiCast workspace. From the repository root, `uv sync` installs them
with the rest. To use them from another project in the workspace, add them with
`uv add equicast-metrics`.

It needs Python 3.11.5 or newer.

## Use it

```python
from equicast_metrics import CAGR, MaxDrawdown, SharpeRatio, TrailingRange

bars = provider.history("MSFT")  # any equicast-market provider; a list of PriceBar, oldest first

CAGR(5).calculate(bars)  # 0.18 means 18% a year over the last 5 years
MaxDrawdown(1).calculate(bars)  # -0.22 means a 22% fall from the peak
SharpeRatio(1, risk_free_rate=0.04).calculate(bars)  # annualised
TrailingRange().calculate(bars)  # (low, high) over the last year
```

Figures are fractions (0.245 is 24.5%), and the period is in whole years, counted back from the
latest bar.

## More

- [Python guide](docs/guides/python.md)
- [Changelog](CHANGELOG.md)

Licensed under Apache-2.0.
