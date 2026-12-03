# Changelog

All notable changes to `equicast-api` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- The equiCast API as a standalone package: health and readiness checks, sign-in, settings, logs, accounts, holdings, pies and market data (Screener and instruments).
- Requests need an API key unless authentication is switched off, and errors are reported as problem details.

### Changed

- Settings are read from `EQUICAST_API_*` environment variables or a `.env` file; an example is in `.env.example`.
