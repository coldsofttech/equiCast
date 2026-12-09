# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- The market data code now lives in `equicast` as `equicast.market`; the separate `equicast-market` package is gone.

### Added

- `equicast` is released to PyPI as compiled wheels for Windows, Linux and macOS, with the market package built in.
- `equicast.integrations`: read positions and trades from a generic CSV or a Trading 212 export.
- `equicast`: accounts, pies, holdings, transaction imports and market search, stored on your own computer.
- `equicast.screener`: a local, searchable copy of market figures that you can filter and sort.

### Changed

- The project is now licensed under the Apache License 2.0 (was MIT).
