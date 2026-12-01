# Changelog

All notable changes to `equicast-metrics` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Growth and risk figures calculated from a price history: compound annual growth (CAGR), buy and sell pressure, volatility, the Sharpe ratio, the largest drawdown and the trailing price range.
- Each figure is a class with a `calculate` method, with its settings (such as the number of years) given when you create it.
- Dividend frequency names how often a dividend is paid from the number of payments in a year.
- A figure that cannot be measured, such as one over a history that is too short, gives `None` instead of a made-up number.
- A number of years below 1, or a negative payment count, raises a `MetricsInputError`.
- Problems are written to the equiCast log files, and nothing is printed on its own.
