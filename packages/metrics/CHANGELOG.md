# Changelog

All notable changes to `equicast-metrics` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Growth and risk figures calculated from a price history: compound annual growth (CAGR), buy and sell pressure, volatility, the Sharpe ratio, the largest drawdown and the trailing price range.
- Dividend frequency, which names how often a dividend is paid from the number of payments in a year.
- Settings for each figure, such as the number of years, can be given when you create it.
- A figure that cannot be measured, such as one over a history that is too short, gives `None` instead of a made-up number.
- Invalid inputs, such as a number of years below 1 or a negative payment count, raise a clear error.
- Problems are logged for your application to collect, and nothing is printed on its own.
- A small public interface: only what applications need is public, and internal names start with an underscore.
