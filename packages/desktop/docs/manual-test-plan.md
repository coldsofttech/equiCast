# Desktop manual test plan

A checklist for exploring `equicast-desktop` by hand on a real Windows machine, covering the user
journeys described in [the desktop README](../README.md). Use it to catch what the automated suite
(see [Testing](testing.md)) does not: visual glitches, timing, real window behaviour, and anything
in the areas the suite does not yet reach.

Run it against a built app (setup or portable zip) or `uv run equicast-desktop` from source. Use a
throwaway data folder (`%LOCALAPPDATA%\ColdSoft Technologies\equiCast`) so you are not testing
against your real data; rename or back it up first if it exists.

Legend: **[auto]** marks a journey the Playwright/pytest suite already covers at least partly
(`packages/desktop/tests/e2e`) — skim it rather than testing from scratch. **[gap]** marks a journey
with no automated coverage at all today, so test it the most thoroughly.

## 1. First run and accounts **[auto]**

- [ ] First launch shows the welcome/registration screen, no stale data
- [ ] Register a user: password rules enforced, security questions required
- [ ] Register with a weak/mismatched password, confirm inline validation messages
- [ ] Log in with the new account; log out; log back in
- [ ] Create a second local account; switch between accounts; confirm each sees only its own data
- [ ] Forgot password: answer security questions correctly → can reset; incorrectly → refused
- [ ] Delete an account from the switcher; confirm its data is gone and others are unaffected
- [ ] Close and relaunch the app: session/login state behaves as expected (signed out, or remembered, per design)

## 2. Dashboard **[gap]**

- [ ] Net worth and total gain figures match the sum of accounts
- [ ] The sticky bar at the top updates net worth/gain as you scroll
- [ ] Each account tile shows its value and profit/loss, and navigates to that account
- [ ] Watchlist section shows the first five instruments of pinned watchlists, with a working "See all"
- [ ] Goals section shows the first three active goals, with a working "See all" and add button
- [ ] Empty states: no accounts, no watchlists pinned, no goals — each shows sensible empty content, not errors
- [ ] Figures refresh after adding a transaction elsewhere, without a manual reload (or reload clearly updates them)

## 3. Accounts and pies **[gap for pies; partial auto for accounts]**

- [ ] Create an account of each supported type (e.g. ISA, General); rename it; delete it
- [ ] Create a pie inside an account; rename it, change its description and icon
- [ ] Set target allocations on a pie; confirm the rebalance view reflects them
- [ ] Add a holding to an account directly, and to a pie
- [ ] Move a holding between two pies, and between a pie and the account itself
- [ ] Delete a pie that still holds positions — confirm the expected prompt/behaviour
- [ ] Verify account and pie totals roll up correctly to the dashboard

## 4. Transactions **[auto for import-sourced ones; manual entry is a gap]**

- [ ] Add a buy transaction by hand: ticker, quantity, price in the market's native unit (e.g. pence
      for a London share), date, fees
- [ ] Add a sell transaction against an existing holding; confirm realised profit/loss is shown
- [ ] Edit a transaction; confirm downstream figures (holding cost, P/L) update
- [ ] Filter the transaction list (by account, pie, date range, type)
- [ ] Delete a transaction; confirm the holding and totals update
- [ ] Enter a price in a currency different from your account currency; confirm conversion in your
      display currency is correct

## 5. Imports **[auto]**

- [ ] Import a plain CSV of positions/trades; review screen shows parsed rows before saving
- [ ] Import a Trading 212 export; same review step
- [ ] Import a file with bad rows (bad ticker, bad date, malformed number) — confirm problems are
      called out per row, not just a blanket failure
- [ ] Map an unrecognised ticker to a known instrument during review
- [ ] Cancel out of an import before confirming — confirm nothing was saved
- [ ] Re-run the same import twice — confirm duplicate handling behaves sanely
- [ ] Check import history after a completed import

## 6. Market data and instrument pages **[partial auto via search]**

- [ ] Search (Ctrl+K) for a stock, an ETF, a fund, an index, a currency pair, a future and a crypto
      asset; confirm each type of result opens its own instrument page
- [ ] Instrument page: price chart loads and its range selector works
- [ ] Key figures, news and dividends sections populate, in your display currency
- [ ] ETF/mutual fund page additionally shows top 10 holdings, sector weights and asset allocation,
      where Yahoo Finance has them — and degrades gracefully when it does not
- [ ] Star an instrument from its page (or Ctrl+D) and from a Screener result; confirm it lands in
      watchlists
- [ ] Price/news/dividend data is clearly dated, so staleness is visible

## 7. Risk and diversification **[gap]**

- [ ] A holding, pie and account each show a risk level (1–7) in their header, derived from past
      price movements
- [ ] Open the risk chip and confirm it explains the figures and why that level was given
- [ ] Sector view: shows which sectors an account/pie is really in (looking inside funds), with
      bonds, cash and unclassified shown separately
- [ ] Concentration label (Well spread / Moderate / Concentrated) appears and the date fund data was
      fetched is shown
- [ ] Without Pro/Trial: confirm concentration measures, holdings-behind-each-sector and industry
      breakdown are correctly locked, with a clear upsell rather than an error
- [ ] With Pro/Trial active: confirm those same features unlock and show real data

## 8. Performance tab **[gap]**

- [ ] Value-over-time chart vs. amount invested renders for an account and a pie
- [ ] Sector, asset and market cap allocation charts render and sum to 100%
- [ ] Growth over each available period (1–10 years) can be selected
- [ ] Holdings heatmap shows the 30 largest holdings with balanced tile sizing
- [ ] Without Pro: heatmap colour modes, period returns, grouping, "Other" expansion and image export
      are locked; with Pro, confirm each works, including that the exported image looks correct

## 9. Screener **[gap]**

- [ ] Screener loads a local copy of market data for known securities without a live network call
- [ ] Filter by instrument type, sector, and at least one numeric figure (e.g. market cap, dividend
      yield)
- [ ] Sort by each sortable column
- [ ] Chart view reflects the current filtered/sorted set
- [ ] Star an instrument directly from a Screener result row
- [ ] Clear filters returns to the full unfiltered list

## 10. Watchlists **[gap]**

- [ ] Each built-in watchlist (holdings & movers, global markets, day's winners/losers, 52-week
      high/low, high dividend yield) shows correct instrument counts, capped at 25 where documented
- [ ] Ex-dividend-soon watchlist is visible only with Pro, and correctly hidden/locked otherwise
- [ ] Create a custom watchlist; add instruments via the **+** search; remove one
- [ ] Reorder watchlists by dragging the grip, and by keyboard (focus + arrow keys)
- [ ] Reorder instruments within one list the same two ways
- [ ] Un-star an instrument from its page/Screener and confirm it disappears from custom lists (but
      not from history-based built-ins, which follow Screener scope rather than stars)
- [ ] A watchlist instrument outside your Screener scope is excluded from the history-based lists

## 11. Goals **[gap]**

- [ ] Open Goals from the Dock and via Ctrl+Shift+G
- [ ] Create a goal with a target amount (shown in your display currency) and a target date
- [ ] Fund it by a percentage of an account/pie, and by a fixed amount; confirm progress reflects both
- [ ] Mark progress until it reaches 100% — confirm it is auto-marked achieved
- [ ] Reopen an achieved goal; archive a goal; delete a goal
- [ ] Filter the goals list (left panel) and sort by each column heading
- [ ] Confirm a goal correctly lists which accounts/pies fund it, and that dividends, forecasts,
      notifications and manual contributions are NOT folded into its progress (per the documented
      scope)

## 12. Profile and settings **[auto]**

- [ ] Change currency, confirm figures across dashboard/accounts/instrument pages convert correctly
- [ ] Change tax details and confirm they affect the figures that use them (e.g. profit/loss)
- [ ] Switch market data vendor if more than one is offered
- [ ] Switch theme (light/dark/system) and confirm it applies instantly app-wide, including charts
- [ ] Change password; confirm old password no longer works and new one does
- [ ] Change security questions; confirm password reset now uses the new ones
- [ ] Open the log viewer; confirm it shows recent activity and can be exported/copied
- [ ] Change profile photo; confirm it persists after restart
- [ ] Toggle hiding balances (the eye icon) throughout the app

## 13. Licensing (Trial/Pro) **[gap, no coverage at all]**

- [ ] **App settings → License**: generate a device ID
- [ ] Request and load a Trial `.eclic` file; confirm Trial features unlock and the expiry date shown
      matches "14 days from issue"
- [ ] Request and load a Pro `.eclic` file; confirm Pro features unlock and expiry shows "1 year"
- [ ] Paste a license key directly instead of choosing a file; same checks
- [ ] Let a Trial expire (or use an expired test license) — confirm Pro features re-lock cleanly, with
      no crash and no silently-stale unlocked UI
- [ ] Remove an active license — confirm immediate re-lock
- [ ] Load a license file issued for a different device ID — confirm it is rejected with a clear
      message
- [ ] The "Show more" compare table under License matches the table in the README/website

## 14. Cross-cutting checks

- [ ] Resize the window to a small size — confirm layouts reflow without clipped or overlapping
      content on at least Dashboard, an instrument page and the Screener
- [ ] Keyboard-only pass: tab order, focus visibility, Ctrl+K, Ctrl+D, Ctrl+Shift+G, Esc to close
      dialogs, Enter to submit forms
- [ ] Kill the app mid-write (e.g. while saving an import) and relaunch — confirm no data corruption
- [ ] Verify no outbound network call happens for anything the docs promise is local-only (Screener
      data, risk figures) — watch the log viewer or a network monitor
- [ ] Uninstall via the Windows setup: confirm the prompt to keep/remove data, and to keep/remove Pro
      add-ons separately, both behave as documented in the main README

## How this maps to automated coverage

Sections marked **[gap]** above (Dashboard, pies specifically, risk/diversification, Performance,
Screener, Watchlists, Goals, Licensing) have no tests today under
`packages/desktop/tests/e2e/specs`. If a manual pass turns up a real bug in one of them, consider
adding a regression spec there afterwards — see [Testing](testing.md) for how the suite is organised
and run.
