# Screener scope

The first step of a refresh (price, day change, market cap, sector, industry) always covers every
listing, about 30,000 securities, in about 30 batch requests. The scope limits the **second step**
only: the website, the growth and the weekly chart over `growth_years`, which cost one request per security.
A security out of scope keeps its first-step figures and is still listed; it just has no website,
growth or chart.

## Representation

A scope (`equicast_screener.Scope`) is:

| Part | Meaning |
|---|---|
| `everything` | When true the rules are ignored and every security is in scope. |
| `rules` | `ScopeRule(field, values)`. A security is in scope if **any** rule matches (OR between rules); inside a rule it matches if its field is **any** of the values (OR). |
| `limit` | Optional cap: keep only this many of the securities the rules match, the largest by market cap. |

Fields: `type`, `region`, `exchange`, `sector`, `industry` (matched on the stored value) and
`tickers`, a list of symbols that are always included, whatever the limit. AND inside a rule is not
built yet.

`limit` ranks only what the rules match (never the whole market) and does not apply to `tickers`.
It is how the default scope caps itself, and the panel offers it as "Only the largest N".

### First-run default

A user who has not saved a scope gets one region rule, the country of the computer's locale, with a
limit of 3,000 (`[screener.scope]` in `sync.screener.toml`). The locale country is mapped to the
region values used by the Screener data (lower-case country codes such as `gb`, `us`); if the locale
is unknown or the Screener has no securities there it falls back to `us`. The default is not saved:
it is computed until the user chooses. Because rules are OR, the default covers every kind of
security in that country, not only stocks and ETFs; a type restriction needs the AND that is
deferred.

## Storage

In the app database (`equiCast.db`), not in `cache.db`, so Reset cache does not lose it
(migration `0014`):

- `users.scope_saved`, `users.scope_everything` (booleans, default false) and `users.scope_limit`
  (nullable integer). `scope_saved` tells a chosen scope from the default.
- `scope_rules`: one row per rule (`user_id`, `field`, `values` as JSON). Deleting a user deletes
  their rules.

`equicast.UserStore.scope`, `scope_of_guid` and `set_scope` read and write it.

## What the refresh does

`ScreenerSync` takes an optional `scope` callable, read when the second step starts, so a scope saved
during the first step applies at once. `look_up_details` keeps only the due securities whose symbol
is in `ScreenerStore.scope_symbols(scope, ready_only=True)` and keeps the existing order (the 100
largest, the 100 smallest, and so on inwards). The step's progress total is the number of in-scope
securities that have figures, so the counter reflects the scope.

- **Widening** looks up only the securities newly in scope (the ones never looked up, or whose
  lookup is stale). **Narrowing** deletes nothing.
- Saving a scope that has something new to download starts the refresh. One still on its first step
  is left alone; one on the second step is stopped and started again, because it holds its list.
- **Speed.** The second step measures securities per second once it has done
  `min_measured` lookups and keeps the last figure in the Screener's `meta` table. The preview
  estimates from it, else from `lookups_per_second`.

## API

Under `/api/v1/users/{user_id}/market/screener`:

| Route | Purpose |
|---|---|
| `GET /scope` | The user's scope (`saved` is false for the default). |
| `PUT /scope` | Save a scope (`422` for an unknown field or an empty rule). Starts the lookups if there is something new. |
| `GET /scope/options` | Each field's values with how many securities have them, largest first, and `details_ready` (false until sectors and industries are known). |
| `POST /scope/preview` | For a scope: `total`, `in_scope`, `to_download` and `seconds` (an estimate). Nothing is saved. |

`GET /screener` marks each row `in_scope`, and `GET /screener/status` has `growth`, the number of
securities with a one-year growth, and `in_scope`, the number of securities with figures that are
in the user's scope (all of them for Everything).

`GET /screener?in_scope=true` lists only the securities in scope, so the total, the paging, the
growth filter and the sorts all see just those (`ScreenFilter.scope`). It changes nothing when the
scope is Everything. When no security with figures is in scope yet (the first step has not finished,
or the scope matches nothing) it is not applied, so the table is never empty for that reason alone.
The condition is built as a sub-query, not a list of symbols, so a scope of tens of thousands of
securities does not hit SQLite's variable limit.

## Desktop

The gear icon on the Screener opens the scope panel (a drawer). It has an Everything / Selected
switch, one card per rule, a summary that stays in view ("4,200 of 29,663 securities, about 20 min
first download") and a footer button that says what saving does. Sector and industry say they are
available after the first download until the first step has finished.

### Hiding securities out of scope

Out-of-scope securities have no chart, growth or website, so the Screener lists only the ones in
scope by default (it asks for `in_scope=true`). A checkbox in the toolbar, "Show all 29,663 (price
only)", lists every security instead; rows out of scope then show price and day change and a
placeholder where the chart would be, and the line above the list says how many have growth. The
header line next to the title reads "N securities in your scope" while rows are hidden and "N
securities" otherwise. The checkbox only appears when the scope hides some securities (`0 < in_scope < ready` in
the status), so it is absent for Everything.

The choice is a per-user setting, `users.screener_show_all` (migration `0015`, default false =
hidden), carried by `MarketSettings.screener_show_all`, `User`, `UserResponse` and
`PUT /users/{id}/settings`. In the settings request it is optional: left out, the stored value is
kept, so the Settings page does not reset it. The Screener saves it through that route and updates
the signed-in user.

## Growth years

`growth_years` (1 to 10, default 1) is saved with the scope per user (`users.scope_growth_years`,
`Scope.growth_years`) and is part of `PUT/GET /screener/scope`. The second step downloads that many
years of daily bars, works the CAGR out over them (`CAGR(years)`) and keeps the weekly closes of the
same span as the chart. Each security remembers how far back it reaches (`instruments.cagr_years`).

- Raising the years makes every security with fewer due again. They count in `to_download`, so the
  panel's request count and the confirm prompt include them.
- Lowering them downloads nothing: `ScreenerStore.shorten_growth` cuts the kept weekly closes to the
  new span and works the growth out again from them (weekly, so it can differ slightly from a
  daily figure).
