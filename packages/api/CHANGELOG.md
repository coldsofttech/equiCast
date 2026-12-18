# Changelog

All notable changes to `equicast-api` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- `sort` and `order` on the accounts page endpoint to sort all accounts by name, type, provider, value, profit or loss, return, pies or holdings.
- Endpoints for a page of accounts, and for an account's or pie's info, figures, quantities, icons and today's change.
- `GET /users/me/accounts/totals` returns the value and profit or loss of all accounts together.
- Settings for rows per page and holding card style.
- A setting for how the Dashboard orders the goals it shows.
- A setting for how the Dashboard ranks accounts, and `include=today` on the accounts list to add each account's change since the previous close.
- Market data is fetched in the background, with a status, a refresh-now and a way to pause it for an open search.
- Import previews and saves show progress and each instrument's name and type.
- Several instruments can be fetched at once with `GET /instruments?symbols=AAPL,MSFT`, and history can be limited with `start` and `end`.
- Holdings say whether they are delisted, and a `Server-Timing` header shows where time went.

### Changed

- Sorting the accounts page by value, profit or loss, return, pies or holdings is much faster after the first load.
- The default price period is now 1D and the default page size is 10 rows.
- Instrument prices, history, news and other details come from the stored market data, and are fetched only when nothing is stored.
- Account and pie pages, history and imports are much faster, and may return `pending: true` while data is still loading.
- Price refresh timing is one app-wide setting; the per-user setting is deprecated and ignored.

### Fixed

- Charts fill in on their own after a first start, and delisted or unpriced holdings are no longer asked about on every request.
- An unknown pie or holding answers 404 instead of a server error.
- Quitting during a market sync and failed price refreshes no longer log long errors.

## [0.1.0] - 2026-12-13

### Added

- Endpoints to check for Pro index comparison and get an index history to compare with.
- Endpoints to list and serve add-on screens, and to get the Pro heatmap figures.
- Endpoints to check, install, remove and request a license.
- The settings and user responses include `risk_view` (`single` or `composition`).
- The instrument risk response includes `type_label`, `lowest_level` and `highest_level`.
- Risk level endpoints for an instrument, a pie and an account, and a `risk` field on an instrument's key figures. With the Pro add-on, pies and accounts add composition by level and contributors.
- Sector allocation reports how concentrated sectors are, with a Well spread, Moderate or Concentrated label.
- With the Pro add-on, sector allocation adds the concentration measures, the holdings behind each sector and the industry section; without it, it says these are locked.
- Sector allocation says when its fund data was fetched and whether it may be out of date.
- Sector and industry percentages come with a rounded value that adds up to 100.
- Endpoint for the top holdings, sector weights and asset allocation of ETFs and mutual funds.
- Goals endpoints: manage goals and what funds them, with progress, filters and achievement.
- Built-in watchlists report their row cap, and a new endpoint counts each one.
- HTML test reports with test timings, from local runs and as CI downloads.
- The equiCast API as a standalone package that installs from the single `equicast` package, with health and readiness checks.
- Settings read from `EQUICAST_API_*` environment variables or a `.env` file, plus TOML config files for the Screener defaults.
- API key protection that can be switched off, errors reported as problem details, and problems written to the equiCast log files.
- Sign-in that returns a token for the signed-in user's routes under `/api/v1/users/me/...`. Sessions expire after 30 idle minutes and end on sign out, account deletion, and password change or reset.
- Profile, password change and a forgotten password reset with security questions.
- Settings for currency, transaction type, tax details, the market data vendor and the log level, and a way to delete your account with its market and Screener data.
- Investment accounts, holdings found by ticker search, ISIN overrides and a search across them, with values, profit or loss and profit % in your currency.
- Account value history, summary, sector, asset class, market cap and growth endpoints, counting holdings and pies together.
- Pies with target percentages that total 100%, and moving holdings between a pie and its account. Pie analytics cover realised profit, growth, allocation, and value and invested amount over time.
- Watchlists: manage lists and their symbols, and get each list's figures in your currency, and those of the built-in lists. The default list can't be deleted.
- Transactions per holding, account and pie: list a page at a time, add, change and delete, with shares held and realised profit or loss on each trade.
- An instrument close endpoint returning the close on a given day with the exchange rate to another currency.
- Market data for each holding and instrument: price chart with key events, growth, rating, statistics, about, news and dividends, with pages suited to funds, indexes and futures.
- The Screener: filters, sorting and paging for every security type, ready-made chips, refresh progress and a reset. Each user has their own Screener data and scope.
- File imports for positions, trades and Trading 212 exports: preview (again if needed), commit, list confirmed imports with their holdings and trades, and manage saved ticker mappings.
- `embedded_api` for running the API inside another app, including its error format, request limit, logging, startup refresh and shutdown.
- A `scripts/local.py` helper that switches the equicast packages between PyPI and local checkouts for testing before release.

### Changed

- Sector allocation contributors now include each holding's full name.
- The `ex-dividend` built-in watchlist needs Pro: it is marked `pro_locked` and its figures are refused without it.
- Sector allocation now looks through funds, and adds non-equity buckets, unclassified holdings and coverage.

### Fixed

- The API contract tests no longer fail when a market data lookup is slow.
- Closing the desktop app while requests are still running no longer prints error tracebacks.
- Changing a transaction accepts `pie_id` to move it, and a trade is no longer left out of the holdings.
- A transaction price is read in the listing's currency, so a `GBp` price is costed in pounds.
- The compiled build includes its settings files, so it starts correctly.
