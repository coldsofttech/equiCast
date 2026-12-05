# Pies

How a pie keeps holdings and target allocations, and how quantity moves between a pie and its account. For what users see, read the Accounts section of the [README](../README.md).

## Data

Migration `0017_pie_holdings.py` adds `pie_holdings`: `pie_id`, `symbol` (case-insensitive), `quantity`, `average_price` and `target_pct`. `(pie_id, symbol)` is unique and `target_pct` must be between 0 and 100. There are no foreign keys, as with the other tables, so deleting a pie or an account deletes its `pie_holdings` in code (`PieRepository.delete` and `delete_for_account`).

Account holdings and pie holdings are separate rows. The same symbol can sit in several pies and directly in the account, each with its own quantity.

## Rules

- A saved, non-empty set of allocations totals exactly 100%. Each allocation is above 0 and at most 100, to 2 decimals, with no repeated symbol. An empty pie is allowed. The check runs in `validate_allocations` (core), and the UI sums in whole hundredths of a percent to avoid floating-point drift.
- The one exception to "above 0" is stored data: importing a symbol new to the pie creates it at 0%, so the 100% total still holds. It has to be given a target before the next save.
- Replacing allocations is atomic. A holding left out of the set that still has a quantity is refused (`PieHoldingInUseError`, 409); nothing is saved.
- Deleting a pie is refused while any holding has a quantity above 0 (`PieNotEmptyError`, 409). It does not look up prices, so it works offline.

## Moving quantity

`PieRepository.move` changes both tables in one transaction. `percent` is of the quantity the source holds at that moment; 100 moves the exact remainder, other values round the moved quantity to 8 decimals. The moved quantity joins the destination at a weighted average price, and the source keeps its own average price. Targets never change. An export leaves the pie row and its target in place, even at quantity 0. Exporting a symbol the account does not hold creates an account holding with only the ticker, quantity and price.

## Actual weight and drift

`core` has no market dependency, so the caller passes `price_of(symbol)`. A holding's value is `quantity x price`; a holding with no quantity needs no price. Actual weight is a holding's value over the pie's total value, and drift is actual minus target in percentage points. A holding with a quantity but no known price has no value, weight or drift and is left out of the total. The API supplies the latest quote from the user's market provider.

## Endpoints

Under `/api/v1/users/{user_id}/accounts/{account_id}/pies`:

| Method and path | Purpose |
| --- | --- |
| `PATCH /{pie_id}` | Change name, description or icon |
| `DELETE /{pie_id}` | Delete the pie (409 while a quantity remains) |
| `GET /{pie_id}/holdings` | Holdings with target, actual weight and drift |
| `PUT /{pie_id}/holdings` | Replace the allocation set |
| `POST /{pie_id}/import` | Move a percentage from the account into the pie |
| `POST /{pie_id}/export` | Move a percentage from the pie into the account |

## Interface

The pie page is `/accounts/:accountId/pies/:pieId` (`PieDetail`). `AllocationEditor` holds the rows, live total and Auto-rebalance; its helpers are in `features/accounts/utils/allocation.js`: `scaleToFull` (Proportional and Match actuals, remainder to the last non-zero row) and `splitEvenly` (Equal split, remainder to the last row). `PieMoveForm` is the Import and Export drawer.
