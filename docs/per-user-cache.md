# Per-user cache and shutdown

## Layout

Every user has a GUID (`users.guid`, migration `0013`). Their data lives under
`<app dir>/cache/<GUID>/market` and `<app dir>/cache/<GUID>/screener/cache.db`.
Icons and news thumbnails belong to no user and use `cache/shared/market`.

## API

The market routes are served under `/api/v1/users/{user_id}/market/...`. The `Guid` dependency in
`equicast_api/routers/v1/market/common.py` turns the path id into the GUID (404 if the user does
not exist) and keys the store, market search and sync per user. `/api/v1/market/icon` and
`/api/v1/market/news-image` stay unscoped. The desktop UI remembers the signed-in user's id and adds
the `/users/{id}` prefix to `/market/...` paths in `api/core/api.js`.

## One download at a time

All users share one IP address, so `equicast_screener/sync/download_slot.py` holds one lock that a
refresh takes before it downloads. A waiting refresh gives up when it is stopped.

## Shutdown

`equicast_api/lifecycle.py` `shutdown_screener()` stops every sync, waits for its threads
(`ScreenerSync.stop(wait=...)`) and stops live quotes. `run_ui` calls it in a `finally` around the
shell. Rate-limit pauses wake on the stop event. A stopped refresh is not marked complete, so it
resumes at the next start.
