# Changelog

All notable changes to `equicast` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- A market database shared by all users, kept up to date in the background for held and watched symbols, and readable without waiting on the data vendor.
- A page size setting (5, 10, 25, 50 or 100 rows) and a holding card style setting (normal or slim) for each user.
- A setting for how the Dashboard ranks the accounts it shows.
- A setting for how the Dashboard orders the goals it shows.
- News thumbnails are kept once fetched, up to 1000 for 30 days.
- The market sync makes way for an open search and keeps each market's open or closed state up to date.
- Holdings are flagged as delisted when a ticker has no usable market data.
- Market cap bands now fill in.
- The Screener refresh can be paused and resumed.
- A pie's holdings for a whole account, and a goal's progress, can be read in one go.
- A quick search for looking up many symbols at once.
- Progress reporting while import previews and saves run.

### Changed

- New users start with the 1D price period and 10 rows per page.
- The default watchlist is pinned when it is first created, so it shows on the dashboard straight away.
- Price history, news, events, dividends, fund holdings and market open state come from stored data first, and from the vendor only when nothing is stored.
- A symbol Yahoo Finance cannot find is not asked about again for 15 minutes.
- Market data updates, imports, holdings and price history are faster, and new or imported holdings update first.
- Imports read European-style numbers such as `1.234,56` and negatives in brackets, and refuse ambiguous ones like `1,234`.
- Saving to the local databases is all-or-nothing, so a failed save leaves nothing behind.
- The market data cache now lives in the shared market database, and the old `cache.db` is deleted on first use.
- A committed import result says which account it went into.

### Fixed

- A busy market database no longer fails a page that had to fetch data.
- Moving a holding into or out of a pie now moves its real trades instead of adding a made-up opening row.
- An import keeps the ISIN of each matched instrument, and holdings saved without a name can be filled in afterwards.
- Price history that ended long ago, as a delisted symbol's does, is no longer cached.

## [0.1.0] - 2026-12-13

### Added

- Add-ons can unlock comparing a holding, pie or account with a market index.
- Add-ons can bring their own screens, and supply Pro heatmap figures.
- Users can store how pie and account risk is shown: one level or by composition.
- Set, remove, check and request a Trial or Pro license for the Pro add-ons.
- Add-ons can also be loaded from an add-ons folder, after those installed with pip.
- A holding's risk rating names its kind and the range of levels that kind allows.
- Seven risk levels, from Minimal to Very high, with the rules that limit the level by kind of instrument.
- A risk level for a holding, from how much its price moves and the kind of instrument it is.
- A risk level for a pie or account, which reflects how its holdings move together.
- How concentrated sectors are: the number of groups and coverage, with a Well spread, Moderate or Concentrated label whose thresholds are guidance and set in a configuration file.
- Percentages rounded for display so they still add up to 100%.
- A licensed add-on can now supply Pro diversification insights, from what each holding puts into each sector.
- Fund data and sector look-through say when the figures were fetched, and flag old ones.
- What ETFs and mutual funds hold: top holdings, sector weights and asset allocation.
- Goals: targets funded by shares of accounts and pies, with progress and automatic achievement.
- HTML test reports with test timings, from local runs and as CI downloads.
- The core library behind equiCast, which never prints or exits so any front end can reuse it. Works with Python 3.14 and newer.
- Sign-in with a local user database, with each user's data kept on their own computer, and profiles with a name, username and picture.
- Password changes that refuse a password you used before, and a forgotten password reset with security questions.
- Settings for currency, transaction type and tax details, and a way to delete your account.
- Investment accounts, pies and holdings, with pie target allocations, actual weight and drift, and moving quantity between an account and its pies.
- Watchlists: follow instruments without holding them, with notes, pinning and the price when added, plus built-in lists such as your holdings, winners and losers and holdings going ex-dividend soon. The default list can't be deleted.
- Watched symbols get their chart downloaded, even outside the Screener's scope.
- Trades per holding: list, add, edit and delete, with the shares held and the profit or loss realised on each sell.
- Holdings, pies and accounts valued at the latest prices in your currency, with their value and profit or loss over time.
- Spreads of a total value across asset classes, market cap bands, sectors and industries.
- `equicast.market`: search instruments and get quotes, price history, dividends, news, profiles and key figures from a market data vendor you choose, with answers cached.
- `equicast.screener`: a local copy of figures for every known security that you can screen and search, with a saved scope per user, including each one's growth and volatility.
- `equicast.integrations` and `equicast.imports`: import positions and trades from CSV and Trading 212 files, with a preview, ticker mapping and duplicate detection, and a record of every import.
- `equicast.metrics`: growth and risk measures, including blending growth rates by current value. Its log records go to `core.log`.
- `Workspace` keeps a user's Screener data and market cache together, and `delete()` removes them.
- `EquiCast(path)` opens the database once and `login()` returns a `Session`, so no call needs a user id.
- Everything a user interface or command line needs is public in grouped packages; anything starting with an underscore is private.
- Compiled wheels for Windows, Linux (x86-64 and ARM) and macOS (Intel and Apple silicon), so one install is all an application needs.

### Changed

- Windows builds are 64-bit only; use 64-bit Python.
- Trial and Pro license requests now go to a new contact email address.
- Sector diversification reports each holding's full name.
- `ex_dividends_soon` needs the Pro add-on, and returns `None` without it.
- A fund sector Yahoo Finance adds that equiCast does not know is kept under a readable name and logged once.
- New `diversify` looks through ETFs and mutual funds into sectors, keeping non-equity and unclassified value apart.

### Fixed

- `transactions.update` takes `pie_id` to move a trade, and a trade on an account that lacks the holding now creates it.
- `transactions.add` and `update` take the listing's `currency`, so a price in pence is costed in pounds.
- An account or pie with a holding that has no trades no longer fails to show today's change.
- The Screener works in compiled installs.
