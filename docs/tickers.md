# Tickers

The Screener starts from a list of securities, so it has something to show before any price is
fetched. The list is shipped with the app and can be extended without a release.

- **Shipped list**: `equicast_screener.listings` holds TOML files, one folder per region
  (`us`, `uk`, `europe`, `americas`, `asia-pacific`, `middle-east-africa`, `global`) and one file
  per type (`stocks`, `etfs`, `funds`, `indexes`, `currencies`, `futures`, `crypto`). Indexes and
  futures sit under the country of their market (`eu` for a pan-European index, in `europe`);
  `global` holds only currencies and crypto. A file has a
  `region`, a `type` and a list of `symbols`; a file that spans several countries has a `[[group]]`
  per country, with its own `region` and `symbols`. A listing's name, exchange and currency are not
  kept in the files: the Screener takes them from the market data vendor (and refreshes them every
  `profile_fresh_days`), so a ticker that moves exchange is never described wrongly.
  `listings.catalog.all_listings()` returns every listing once per symbol.
- **Generated**: `packages/screener/tools/listing.py` rebuilds the files from Yahoo Finance (see its
  `--help` for `--region` and `--type`). Indexes, futures, currencies and crypto come from lists in
  the tool. Review the diff and commit it; do not edit generated files by hand. The tool is
  maintainer-only and is not part of the published package. `listing.py` is a thin entry point;
  the work is split into the `tools/build/` package by role:
  - `config.py`, `markets.py` and `curated.py` hold the settings, the markets to screen (grouped
    into the shipped folders) and the hand-kept listings.
  - `yahoo.py` (`YahooScreener`) and `indexes.py` (`IndexScraper`) fetch from Yahoo Finance.
  - `writer.py` (`ListingWriter`) renders and writes the TOML files.
  - `builders.py` (`ScreenedBuilder`, `CuratedBuilder`) decide which files to build, and `cli.py`
    (`ListingCli`) parses the options and runs them.
- **Community list**: `equicast.CommunityTickers` downloads `pages/tickers.json`
  (`{"version": 1, "listings": [...]}`), keeps it in the `Config` folder, falls back to the copy
  shipped in `community/data/tickers.json`, and hands the listings to the market package with
  `listings.catalog.set_extra`. A community listing replaces a shipped one with the same symbol,
  so a name or type can be corrected as well as added. Entries need a `symbol`, a `name` and a
  `type` (`EQUITY`, `ETF`, `MUTUALFUND`, `INDEX`, `CURRENCY`, `FUTURE` or `CRYPTOCURRENCY`); the
  `exchange`, `region` and `currency` are optional. Others are ignored.
- **Published**: `.github/workflows/pages.yml` deploys `pages/` to
  `https://coldsofttech.github.io/equiCast/tickers.json`. The desktop app downloads it on start,
  with the other community lists.
- **Offline**: a failed download leaves the stored list as it was.
- **Used by**: the Screener's refresh (see `screener.md`) adds every shipped and community ticker to
  its store, so a ticker added here is screened after the next refresh.

## Requests

Someone who cannot find a ticker in search or the Screener follows **Request this ticker on
GitHub**, which opens a prefilled issue (`templates/ticker.md.tmpl`, labelled `ticker-missing`, like
the ISIN request) with what they searched for. To add it without a release, copy its details into
`pages/tickers.json` and merge to `main`:

```json
{
  "version": 1,
  "listings": [
    {
      "symbol": "VWRL.L",
      "name": "Vanguard FTSE All-World UCITS ETF",
      "type": "ETF",
      "exchange": "LSE",
      "region": "gb",
      "currency": "GBP"
    }
  ]
}
```

Check the symbol on Yahoo Finance first: it is the one equiCast uses.
