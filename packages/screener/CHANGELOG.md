# Changelog

All notable changes to `equicast-screener` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- The symbols a Screener scope covers can be listed, and the growth and charts kept can be cut back to fewer years, through the store.
- Works with Python 3.11.5 and newer.
- A Python guide, architecture and development notes, and a fuller README.
- A local copy of market figures for stocks, ETFs, funds, indexes, currencies, futures and crypto across the Americas, Europe, the UK, Asia-Pacific, the Middle East and Africa, kept up to date in the background so you can filter, sort and search without waiting on a data vendor.
- Filters for type, region, exchange, sector, industry, market cap, price, day change, P/E, dividend yield, beta and growth, with sorting and paging.
- Fund filters for family, category, age and expense ratio, and currency filters for base and quote currency.
- Volume, 24-hour volume, circulating supply, expiry, open interest and futures category filters for futures and crypto, and a volatility column and sort.
- Ready-made chips such as Top Growers, Steady Growers, Large funds, Low cost, High dividend, Low P/E, Low volatility, Most active, Most volatile, Majors, Stablecoins and Energy, Metals and Agriculture.
- Each security gets its website, growth over 1, 2, 3, 5 and 10 years and a chart of weekly closes, with the number of years downloaded chosen per user.
- Each user can limit which securities get websites, growth and charts, such as only the largest by market cap, while indexes, currencies, futures and crypto always stay in.
- Securities listed on several exchanges are shown once, on their main exchange, unless every listing is asked for.
- Market caps in other currencies are converted to US dollars, and ones that cannot be real are ignored.
- Prices refresh daily, growth and fundamentals weekly and sectors monthly, or on request, with progress shown for downloading prices and looking up sectors.
- Refreshes can fetch on several threads at once, and wait and carry on by themselves when the vendor limits requests.
- Each user has their own Screener data, kept compact on disk and rebuilt automatically if it is deleted.
- A small public interface: only what applications need is public, and internal names start with an underscore.
- Add your own securities to the shipped list, look up which currencies are quoted in pence or other small units, and read the default scope and how fast securities are looked up.
- Starts quickly: parts of the package are loaded only when first used.

### Changed

- Retry waits, database timeout, growth years and the types looked up are kept in the configuration file.
- Screener data from earlier development builds is not upgraded; delete the file and refresh.
