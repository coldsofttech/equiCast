# Community lists

Community lists fill gaps in the vendor's data. Yahoo Finance gives no website for ETFs or market
indexes, so a keyword in the name is mapped to the issuer's or provider's site, which is also where
the icon comes from. It also does not know every ISIN, and the shipped
listings do not hold every ticker.

| Class | List on GitHub Pages | Matches |
| --- | --- | --- |
| `CommunityFundFamilies` | `fund-families.json` | A fund's family or name |
| `CommunityIndexProviders` | `index-providers.json` | An index's name |
| `CommunityIsinList` | `isin-overrides.json` | A ticker and exchange |
| `CommunityTickers` | `tickers.json` | A symbol |

- Each list is kept in the `Config` folder. A failed download leaves the stored list, or the copy
  shipped with the package.
- Website entries need a `keyword` and an `https://` `website`; others are ignored.
- Downloaded website entries are tried before the market package's built-in ones. The first match
  wins, so put a specific keyword before a general one.
- An ISIN entry with an empty exchange matches any exchange. A user's own ISIN comes before the
  list, and the list before the market data vendor.
- A ticker entry needs a `symbol` (Yahoo's), `name` and `type`. It adds to the shipped listings, or
  replaces the one with the same symbol, and is screened from the next refresh. A missing ticker is
  requested as a `ticker-missing` issue.
- To add an entry without a release, edit the file in `pages/` and merge it to `main`.
- A missing ISIN is reported as an `isin-missing` issue. A maintainer replies `/isin` or
  `/isin <ISIN>`, which opens a pull request for the list (see
  [automations](../../../automations/README.md)).
