# Watchlists

`session.watchlists` follows instruments without holding them. Each user has their own lists, and
one of them is always the default, named "Watchlist" when first created.

```python
from equicast import EquiCast

session = EquiCast().login("alex", "password")
watchlists = session.watchlists

tech = watchlists.add("Tech")
watchlists.add_items(["AAPL", "MSFT"], [tech.id])
watchlists.add_items(["VUSA.L"])  # to the default list
watchlists.update_note(tech.id, "AAPL", "Wait for results")

for item in watchlists.items(tech.id):
    print(item.symbol, item.note, item.added_at, item.added_price)
```

## Lists

- `list`, `get`, `add`, `update`, `delete`: names are unique per user, ignoring case. The current
  default list can be edited but not deleted; make another one the default first.
- `reorder(ids)` takes every list id once.
- `set_default(id)` and `set_pinned(id, pinned)`: up to five lists can be pinned.

## Items

- `add_items(symbols, watchlist_ids=None, price_of=None)` adds to the default list unless you name
  others, and returns the symbols each list already had, which are skipped. `price_of(symbol)`
  returns `(price, currency)` or `None`, and is stored as the price when added.
- `move_items` and `copy_items` keep the note and the added date and price. A symbol the target
  already has is skipped and returned, and stays in the source.
- `remove_items` changes nothing if any symbol is not in the list.
- `reorder_items(id, symbols)` takes every symbol in the list once.

## Figures

`equicast.watchlists.watchlist_quotes` returns price, changes, market cap, P/E, yield, 52-week
range and a weekly trend for many symbols. Prices come from one bulk request per batch. The trend,
changes and 52-week range come from the Screener's stored charts, so they are weekly values, and
are empty (`history_pending`) until a chart has been downloaded.

For a refresh to cover watched symbols whatever the saved scope, give `ScreenerSync` the scope
`with_tickers(scope, equicast.watched_symbols(guid))`, using `with_tickers` from
`equicast.screener`. `ScreenerSync.look_up(symbols)` fetches new ones straight away. A symbol the
Screener does not list has no chart.

## Errors

`WatchlistExistsError`, `UnknownWatchlistError`, `UnknownWatchlistItemError`,
`WatchlistPinLimitError`,
`WatchlistDefaultError` and `ValidationError`, all from `equicast.errors`.
