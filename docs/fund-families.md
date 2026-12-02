# Fund issuer websites

Yahoo Finance gives no website for ETFs, so `equicast_market.families.fund` maps a keyword in the
fund family or fund name to the issuer's site. The site is also where the icon comes from.

- **Market package**: ships `families/data/fund.toml`, a `families` list of `keyword`, `website` entries, one per
  issuer, and does no downloading. `set_extra` takes more `(keyword, website)` pairs, which are
  tried before the shipped ones. The first match wins, so put a specific keyword before a general one.
- **Core**: `equicast.CommunityFundFamilies` downloads `pages/fund-families.json`
  (`{"version": 1, "families": [...]}`), keeps it in the `Config` folder, falls back to the copy
  shipped in `community/families/data/fund.json`, and hands the entries to the market package. Entries need a
  keyword and an `https://` website; others are ignored. It shares its download and cache code with
  the community ISIN list (`equicast.community.community`).
- **Published**: `.github/workflows/pages.yml` deploys `pages/` to
  `https://coldsofttech.github.io/equiCast/fund-families.json`. The desktop app downloads it on start.
- **Offline**: a failed download leaves the stored list as it was.

To add an issuer without a release, add it to `pages/fund-families.json` and merge to `main`.
