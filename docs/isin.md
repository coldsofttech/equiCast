# ISINs

The market provider (Yahoo Finance) does not know every ISIN. The library resolves one through a
chain and gives users a way to fill gaps, which replaces the old pipeline that tracked misses in
GitHub workflow runs.

## Resolution order

`equicast.IsinStore.resolve` returns the first hit, with its `IsinSource`:

1. **User override** (`user`): the `isin_overrides` table, keyed by user, ticker and exchange. It
   applies to every account holding that ticker.
2. **Community list** (`community`): `pages/isin-overrides.json`, served by GitHub Pages.
3. **Market provider** (`provider`): the ISIN from the provider's instrument details.

If none is found, the API returns a `report_url`, a prefilled GitHub issue (see below).

## Community list

- Source: `pages/isin-overrides.json`, published by `.github/workflows/pages.yml` at
  `https://coldsofttech.github.io/equiCast/isin-overrides.json`.
- Format: `{ "version": n, "overrides": { "TICKER|EXCHANGE": "ISIN" } }`. An entry with an empty
  exchange (`"TICKER|"`) matches any exchange.
- `CommunityIsinList` (in `equicast.isin`) owns the fetch. The desktop app starts it in a
  background thread at launch; it sends the stored `ETag`, writes the answer to
  `<app dir>/Config/isin_overrides.json`, and keeps the old list if the fetch fails. Until the
  first successful fetch it reads the seed copy shipped in `equicast/community/data/`.
- `POST /api/v1/isin/community/refresh` fetches it again (Settings has a button for this).

## Reporting a missing ISIN

`equicast.report_url` builds a GitHub new-issue address, so no token is needed:

- Title: `[ISIN] <TICKER>.<EXCHANGE>: missing ISIN`
- Label: `isin-missing`, defined in `.github/labels.yml` and created by `.github/workflows/labels.yml`
- Body: a table with ticker, name, exchange, instrument type, market provider and the ISIN if the
  reporter knows it. When the user used **Save & report**, the ISIN is filled in and the issue says
  it is user-entered and unverified.

A maintainer verifies the ISIN, then replies on the issue:

- `/isin` accepts the ISIN a user reported in the issue body.
- `/isin <ISIN>` uses the given ISIN instead, for reports that have none or a wrong one.

`.github/workflows/isin-override.yml` checks the commenter is an owner, member or collaborator,
validates the ISIN (including its checksum) with `.github/scripts/apply_isin_override.py`, and opens
a pull request that updates `pages/isin-overrides.json`. Merging it republishes the list.

In the app, a user with an ISIN they trust can use **Save** (kept on their computer only) or
**Save & report** (kept locally and opens the prefilled issue). `PUT /users/{user_id}/isin/{symbol}`
with `"report": true` returns the issue link as `report_url`.

## API

| Method and path | Purpose |
| --- | --- |
| `GET /api/v1/users/{user_id}/isin/{symbol}` | Resolve the ISIN (`exchange`, `name`, `instrument_type` as query) |
| `PUT /api/v1/users/{user_id}/isin/{symbol}` | Set your own ISIN (`{ "isin", "exchange", "report" }`); with `report`, also returns `report_url` |
| `DELETE /api/v1/users/{user_id}/isin/{symbol}` | Clear it (`exchange` as query) |
| `POST /api/v1/isin/community/refresh` | Fetch the community list again |
