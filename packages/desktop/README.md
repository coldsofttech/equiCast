# equicast-desktop

The equiCast desktop app: manage your investments in a native Windows window. Everything it needs is
built in, so there is no server to set up, and your data stays on your own computer.

## What it does

- **Dashboard**: your net worth, and your top accounts (3 to 5 depending on the window width, ranked by total value, invested value, profit, loss, return, day change or holdings, as chosen in Settings), and the first five instruments of your pinned watchlists, and your first three active goals. Accounts, Watchlist and Goals each have a See all link and an add button. As you scroll, your net worth and total gain stay in a bar at the top.
- **Investment accounts and pies**: see your accounts in a table you can sort by any column, and keep holdings in accounts and pies, set target allocations and
  rebalance, and move holdings between them. Rename a pie or change its description and icon from
  its page.
- **Performance**: value over time against what you invested, sector, asset and market cap
  allocation, growth over 1 to 10 years and a holdings heatmap.
- **Instrument pages**: price chart, key figures, news and dividends in your currency, found with
  ticker search (Ctrl+K). ETF and mutual fund pages also show the top 10 holdings, sector weights
  and asset allocation, where Yahoo Finance has them.
- **Transactions**: add, edit and filter your trades, and see the profit or loss of each sale.
- **Imports**: bring in positions and trades from CSV or Trading 212 exports, and review them before
  anything is saved.
- **Screener**: filter, sort and chart every known security by your own scope.
- **Watchlists**: follow instruments in your own lists, showing each one's type, price and trend. Built-in lists show your holdings and their movers, global markets, the day's winners and losers, shares near a 52-week high or low, high dividend yields and, with Pro, holdings going ex-dividend soon. The history-based ones only cover securities in your Screener scope. Each shows how many it holds; winners, losers, the 52-week and the dividend yield lists stop at 25. Drag the grip, or focus it and use the arrow keys, to reorder your lists and what is in them. The star on an instrument's page or a Screener result follows it in one click; on an instrument's page, Ctrl+D does the same. Press **+** on a list to search for an instrument and add it.
- **Goals**: set a target, such as a home or a holiday, and fund it with a percentage or fixed amount
  of your accounts and pies. See how far it has got, and which goals each account or pie funds. A
  goal is marked achieved when it reaches its target; you can reopen, archive or delete it. Open
  Goals from the Dock or with Ctrl+Shift+G; filter them on the left and sort by the column headings. Targets are in your display currency. Dividends,
  forecasts, notifications and manual contributions are not included.
- **Profile and settings**: currency, tax details, market data vendor, holding card style (Normal or
  Slim, one compact row per holding or pie), themes and a log viewer, with
  password reset by security questions.

## Install

equiCast comes as a Windows setup and a portable zip, for 64-bit Windows. It is not published to
PyPI. To build it yourself, see [Desktop installer](docs/installer.md).

The setup installs equiCast for you alone, or for everyone with administrator rights. When you
uninstall it, your data in `%LOCALAPPDATA%\ColdSoft Technologies\equiCast` is kept unless you choose
to remove it. If Pro add-ons are installed, it also asks whether to remove those; choose No to keep
them for a later installation.

## Run from source

You need Windows, Python 3.14 or newer and Node.js 26 or newer. From the repository root:

```bash
uv sync --locked
npm ci --prefix packages/desktop/src/equicast_desktop/ui
npm run build --prefix packages/desktop/src/equicast_desktop/ui
uv run equicast-desktop
```

| Option | Does |
| --- | --- |
| `--no-window`, `--browser-mode` | Only serves the app and prints the address, so you can use a browser |
| `--dev` | Reloads the front end as you change it |
| `--demo` | Starts empty and unlicensed, without your data or add-ons; what you do is deleted when you close the app. Also works with `equicast.exe` |
| `--version` | Prints the version |

The address printed by `--no-window` includes a one-time token, so do not share it. On systems other
than Windows the app says it needs Windows and exits.

## More

- [Architecture](docs/architecture.md)
- [Development](docs/development.md)
- [Testing](docs/testing.md)
- [Security](docs/security.md)
- [Packaging](docs/packaging.md)
- [Changelog](CHANGELOG.md)

Licensed under Apache-2.0. Setup also asks you to accept the
[terms of use](https://coldsofttech.github.io/equiCast/terms.html).
