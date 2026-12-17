# Changelog

All notable changes to `equicast-desktop` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- A loading indicator shows while a page opens.
- The account page's holding cards fill in their company icons in the background from the stored market data, instead of staying empty.
- The account page refreshes all its figures every minute, quietly and only while it is visible, so a glitch mends itself without a reload.
- Transactions show placeholder rows while they load, instead of "Loading…".
- Sector, asset and market cap allocations load faster and ask again on their own while market data is still being downloaded.
- The account page fills in step by step: its name and details first, then its figures, highlights, today's change and value chart, then its pies and holdings.
- The account page's sticky header shows the real value and profit or loss again instead of NaN.
- The account's risk rating loads right after its value chart first answers, even when some holdings have no market data, and asks again for a short while if it is not rated yet or the request fails.
- The account's value chart shows a small chart-shaped placeholder while its prices load, and fills in once they arrive.
- The account page's Today figures load on their own, so they appear without waiting for the profit summary.
- The account page shows placeholders for the value chart, pies, holdings, allocations, heatmap and transactions while it loads, instead of a blank page.
- The account page's sticky header shows a loading bar instead of "Loading…" for profit / loss while prices arrive.
- The account's holdings heatmap loads once the value chart has answered, so the first load no longer waits on live prices.
- The profit / loss figure shows a loading bar instead of text while prices arrive.
- App settings show how market data is kept up to date, with an update-now button and settings for how often prices refresh and how many requests run at once. The price refresh setting moved here from your own settings and applies to everyone on the computer.
- `--browser-mode` serves the app and prints its address to paste into a browser.
- `--demo` starts an empty, unlicensed app whose data is deleted on exit.
- Importing and saving a file show progress and time left, and importing can be cancelled.
- Holdings with no market data, such as delisted shares, show a Delisted chip and are valued at cost.
- After an import, a notice names the holdings that have no market data.
- The import review shows long lists one page at a time, and looks up names and icons only for the rows on show, so a large file loads faster, and saving no longer waits behind those lookups.

### Changed

- Pages load only when opened, so the app starts faster.
- Money amounts are formatted faster across the app.
- The account page now loads only the account's own details (name, type, vendor, icon and description) while it is rebuilt to load each section separately; holdings, pies and charts return step by step.
- The account page shows its import, delete and edit buttons, headline figures and highlights straight away, each with a loading placeholder, without waiting for live prices.
- An account no longer shows "Loading…" for profit or loss when a holding has no price: after a short wait that holding shows a dash and is valued at cost.
- The Windows app builds faster, as its compiled parts are now built side by side.
- Account and pie pages open with a shimmering outline of the title, figures, risk chip, today's change and cards, and charts and allocations appear only once their data has loaded.
- An account's allocations and transactions load only when you scroll near them, so the top of the page shows sooner.
- The account page does less work on each refresh while prices arrive.

### Fixed

- The sort and rebalance menus close on an outside click or Escape, like the other menus.
- Instrument names show as soon as you review an import, and logos fill in from the top of the list.
- An account that is slow to price no longer keeps asking again and cancelling its own answers, so it fills in instead of staying on "Loading…".
- The charts and allocations on an account no longer reload every few seconds while prices arrive.

## [0.1.0] - 2026-12-13

### Added

- `equicast.exe --activate-license FILE` checks and activates a licence file, and `--version` now prints from the installed app.
- Uninstalling asks whether to also remove installed Pro add-ons.
- Accounts and pies can be compared against a market index; this and comparing a holding with one need Pro.
- Installed add-ons can bring their own screens to the heatmap and App settings; the Pro heatmap options show locked without them.
- Setup asks you to accept the end user licence agreement, also kept as `EULA.txt` in the app folder.
- The Dashboard shows the equiCast logo and name, at the top right and in the bar that stays on screen when you scroll.
- Pro markers now follow your license: an open lock during a trial, and none with Pro.
- See the risk of a pie or account in its header, and choose in Settings between one level and the value by level (Pro).
- See each holding's risk level in its header, with the figures and reason behind it.
- Add a Trial or Pro license, or get your device ID to request one, in App settings.
- See what Trial and Pro include, and compare them with Free.
- Activate a license by choosing its `.eclic` file, or by pasting the key.
- The installed app loads add-ons from an `addons` folder.
- Locked Pro features show a clearer banner with a Manage license button.
- Sector charts show how concentrated your sectors are, with a Well spread, Moderate or Concentrated label. Industry breakdowns need Pro.
- With Pro, clicking a sector shows the holdings behind it, and a new card breaks down industries.
- Sector cards show how much is classified, when fund data was fetched, and loading and error states.
- Edit a pie's name, description and icon from the pie page.
- ETF and mutual fund pages show their top holdings, sector weights and asset allocation.
- Goals: a Goals page (Ctrl+Shift+G) and detail pages, a Dashboard widget, and funded goals shown on accounts and pies.
- Help lists the arrow keys that reorder watchlists and their instruments.
- The Dashboard shows your pinned watchlists, with the first five instruments of the one you choose.
- Accounts and Watchlist on the Dashboard have a See all link and an add button, like Goals.
- The Dashboard keeps your net worth and total gain in a bar at the top as you scroll.
- Watchlists page (Ctrl+Shift+W): your own lists of instruments showing type, price and trend; drag to reorder; built-in lists (your holdings and movers, global markets, winners and losers, 52-week high and low, dividend yield, ex-dividend soon), each with its count; follow from a ticker page or Screener result with the star (Ctrl+D on a ticker page); add instruments by searching. The default list can't be deleted.
- Back and Next arrows on every page that has somewhere to go, also on Alt+Left and Alt+Right.
- Browser tests of Settings, Help, keyboard shortcuts, file imports and their history, hidden balances and password fields, some using live market data.
- HTML test reports with test timings, from local runs and as CI downloads.
- Browser tests of the UI, including profile settings, run on demand, with a plain-English report of what passed and failed.
- The equiCast desktop app for Windows: a native window for managing your investments, with everything kept on your own computer. Needs Python 3.14 or newer when installed as a package.
- A Windows setup and a portable zip, with their checksums.
- A `--no-window` mode that only serves the app, so you can use it in a browser.
- Sign-in with profile tiles, a forgotten password reset with security questions, and sign-out when your session ends.
- Dark, Light and System themes.
- Profile and Settings pages for your name, picture, password, currency, transaction type, tax details, market data vendor and log level, with account deletion.
- A Dashboard with your net worth and each account's value, profit or loss, and pie and holding counts.
- Investment accounts with holdings and pies, sortable by name, value or profit or loss, with live figures in your currency.
- Pies with target allocations and automatic rebalancing, and moving holdings between a pie and its account.
- Account and pie pages with highlights, value over time against what you invested, comparisons, sector, asset and market cap allocation, growth over 1 to 10 years and a holdings heatmap.
- Ticker search, also opened with Ctrl+K, and a search across your accounts.
- A page for each instrument with a price chart and your average price, key events, growth, rating, statistics, news and dividends, suited to stocks, funds, indexes, futures, currencies and crypto.
- What you own of an instrument across accounts and pies, with its value, profit or loss and income.
- Transactions per holding, pie and account: add, edit, delete, filter and sort, with the day's price and exchange rate filled in and the profit or loss of each sale.
- ISIN overrides for securities with a wrong or missing ISIN.
- Imports of positions, trades and Trading 212 exports, with a downloadable template, a review step to match symbols and choose accounts or pies, duplicate detection, saved ticker mappings and a history of imports.
- A Screener for each security type with filters, ready-made chips, sorting, charts, growth, your own scope and refresh settings, and a guide to its scope rules.
- A log viewer in the app.

### Changed

- The free holdings heatmap shows your 30 largest holdings in balanced tile sizes, with the rest in Other.
- The pinned account title bar shows the account type and provider, and the risk chip has more space around it.
- The data information popover reflects V1, explains what a Trial or Pro license does not cover,
  and no longer links to terms, privacy or cookie pages.
- The Ex-dividend soon watchlist is locked without Pro or a Trial.
- On wide screens, the sector card shows its concentration and coverage figures on one line.
- The hint to click a sector now appears as a tooltip on the sector bars.
- On wide screens, the fund data date sits at the right of the classified line.
- A sector's holdings show their full name, ticker and a direct or fund tag, without values.
- Sector allocation now includes what your funds hold, with a short note under the chart for the rest.
- Editing an account opens in a centred window instead of a side panel.
- Dashboard account cards are laid out like goal cards, with holding counts and profit or loss on one line.
- Dashboard account cards use the same font as the rest of the app, and show a loading spinner like watchlists and goals.
- An account with no holdings, direct or in a pie, and an empty pie no longer show an empty value chart, CAGR or transactions.
- Account and pie pages show the value chart and CAGR only once you own shares.
- Watchlists show the app's loading screen while they load.
- Every instrument type now has its own coloured badge, not only stocks and ETFs, and badges are easier to read in the light theme.
- The app window now opens at 1280×720.
- A new account is saved as soon as you choose a username and password; security questions are asked next, until you answer them.

### Fixed

- Saving a file no longer opens a Downloads popup over the app.
- Closing the app no longer logs a harmless "connection forcibly closed" error.
- A holding's transaction forms let you choose the account or a pie, including when editing.
- Trades on pence-priced holdings show the right average price, invested amount and profit or loss, and the chart draws the average in pence.
- Adding a transaction from a pie shows the exchange rate field for holdings in another currency.
- A holding with no shares shows its account and transactions again, so you can add the first one.
- The CAGR card is hidden when there is not enough price history.
- Help now shows the arrow keys as either key, not both pressed together.
- Balances are shown again after signing in, instead of staying hidden from the last account.
- Profile no longer shows a saved message after you edit security answers or remove your photo.
