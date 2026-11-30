# Changelog

All notable changes to `equicast-screener` are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- The Screener keeps a local copy of market figures for every known security, kept up to date in the background, that you can filter, sort and search without waiting on a data vendor.
- Filters cover type, region, exchange, sector, industry, market cap, price, day change, P/E, dividend yield and one-year growth, with sorting and paging.
- Securities listed on several exchanges are shown once, on their main exchange, unless every listing is asked for.
- Market caps in other currencies are converted to US dollars, and ones that cannot be real are ignored.
- Refreshes run daily, weekly or on request, can fetch on several threads at once, and wait and carry on by themselves when the vendor limits requests.
- Each security gets its website, one-year growth and a year of weekly closes in a second step after the prices.
