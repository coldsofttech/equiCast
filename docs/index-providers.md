# Index provider websites

Yahoo Finance gives no website for market indexes, so `equicast_market.families.index` maps a
keyword in the index's name to the provider's site, which is also where the icon comes from. It
works like [fund issuer websites](fund-families.md) and only applies to Yahoo's `INDEX` quote type.

- **Market package**: ships `families/data/index.toml`, a `providers` list of `keyword`, `website` entries, one per
  provider. `set_extra` takes more `(keyword, website)` pairs, which are tried first. The first match
  wins, so put a specific keyword before a general one.
- **Core**: `equicast.CommunityIndexProviders` downloads `pages/index-providers.json`
  (`{"version": 1, "providers": [...]}`), keeps it in the `Config` folder, falls back to the copy in
  `community/families/data/index.json`, and hands the entries to the market package. Entries need a
  keyword and an `https://` website; others are ignored.
- **Published**: `.github/workflows/pages.yml` deploys `pages/` to
  `https://coldsofttech.github.io/equiCast/index-providers.json`. The desktop app downloads it on start.
- **No match**: the UI shows a generic chart icon for an index without an icon (`IndexGlyph`).

To add a provider without a release, add it to `pages/index-providers.json` and merge to `main`.
