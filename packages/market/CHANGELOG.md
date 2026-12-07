# Changelog

All notable changes to `equicast-market` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Market data in one vendor-neutral shape: quotes, price history, intraday bars, dividends, news, events, company profiles and fundamentals.
- Yahoo Finance as the first data vendor, with requests paced and retried, and a clear error when it limits requests.
- Search by name or ticker, leaving out option contracts and money market funds.
- Price charts with growth (CAGR), key events marked on the chart, ratings, key statistics, an about section and news for each holding.
- Dividends with each payment converted to your currency at the rate of its own date.
- Funds, ETFs and indexes get what suits them: earnings are skipped for funds, and fund and ETF issuer websites, fund families and index provider icons come from lists shipped with the package, with a chart icon when no provider icon exists.
- News images are only loaded from trusted image hosts.
- Screener figures for each security: volume, volatility, beta, fund age, expense ratio and category, a currency's base and quote, a cryptocurrency's 24-hour volume and circulating supply, and a future's expiry and open interest.
- A disk cache for answers, with a configurable lifetime for each kind of answer, kept compact on disk.
- Each user can choose their own market data vendor and have their own cached data.
- Settings such as timeouts, retries and cache lifetimes are kept in one configuration file.
- Problems are written to the equiCast log files, and nothing is printed on its own.
