# Changelog

All notable changes to `equicast-market` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Market data in one vendor-neutral shape: quotes, price history, intraday bars, dividends, news, events, company profiles and fundamentals.
- Yahoo Finance as the first data vendor, with requests paced and retried, and a clear error when it limits requests.
- A disk cache for answers, with a configurable lifetime for each kind of answer.
- Fund family and index provider websites are looked up from lists shipped with the package.
- Settings such as timeouts, retries and cache lifetimes are kept in one configuration file.
