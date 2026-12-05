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

## File size

Screener (`cache/<GUID>/screener/cache.db`):

- Each chart is one binary column, `instruments.chart` (`equicast_screener/store/chart.py`): the
  lowest and highest close as two 32-bit floats, then each weekly close as an unsigned 16-bit step
  between them (52 closes take 112 bytes, against about 350 as text). Only the shape is drawn, so
  the 16-bit steps lose nothing the chart shows; the ends come back as stored. `NULL` still means
  never looked up and empty bytes mean history too short to draw. Migration `0002` converts the
  old text `trend` of every row and drops that column, so nothing is looked up again.
- The write-ahead log is emptied (`PRAGMA wal_checkpoint(TRUNCATE)`) when a refresh ends, however
  it ends (`ScreenerSync._run`), and in `shutdown_screener()` after the threads are stopped
  (`ScreenerSync.checkpoint`). A failure is logged only. No new thread is used.
- `auto_vacuum=INCREMENTAL` is set when a file is opened. The setting only takes hold in a new file
  or after a `VACUUM`, so a file made before it is vacuumed once, the first time it is opened (a
  few seconds for a full cache); if that fails it is logged and the file still opens.
  `ScreenerStore.clear()` ("Reset cache") then runs `PRAGMA incremental_vacuum`, so the file
  shrinks. Narrowing the scope deletes nothing, so it does not vacuum.
- No SQLite compression extension is used.

Market cache (`cache/<GUID>/market`, `cache/shared/market`): `DiskStore` opens `diskcache` with a
`Disk` subclass (`compressed_disk()` in `equicast_market/cache.py`) that compresses a pickled value
of 1 KB or more with `zlib` (level 6) and keeps it only if that is smaller. A compressed value is
stored under its own diskcache mode (5), not behind a marker byte, so a plain pickle can never be
mistaken for one; entries written earlier keep the pickle mode and are read as before, so
`CACHE_VERSION` is unchanged. Bytes, text and numbers (icons, images) are left alone. Price
history is the bulk of this cache; zlib took a 1.57 MB sample of value files to 0.55 MB.

## Shutdown

`equicast_api/lifecycle.py` `shutdown_screener()` stops every sync, waits for its threads
(`ScreenerSync.stop(wait=...)`), empties each cache's write-ahead log and stops live quotes. `run_ui` calls it in a `finally` around the
shell. Rate-limit pauses wake on the stop event. A stopped refresh is not marked complete, so it
resumes at the next start.

## Deleted cache file

Everything in `screener/cache.db` can be fetched again, so the app heals itself if the file is
deleted while it runs or before it reopens. `ScreenerStore` keeps its `ScreenerDatabase`, but each
`_connect` first calls `ScreenerDatabase.ensure()`: when the file is missing or has no tables
(a `NullPool` reconnect silently creates an empty file, which gave `no such table: instruments`) it
removes stale `-wal`/`-shm` files of a deleted file, migrates again and re-enables incremental
vacuum, under the migration lock. The cache then behaves as never downloaded. `checkpoint` and
`reclaim` skip a missing file so housekeeping never recreates it. The store counts each recreation (`generation`) and notes it (`take_recreated`).

A refresh that is running notices the recreation (`ScreenerSync._halted`, checked before each
batch is saved and before each lookup is saved) or gets a `ScreenerDatabaseError` in the window
between the check and the query. It then stops its lookup threads, forgets its progress (the status
goes back to "prices"), and runs again from phase 1 as for a never-downloaded cache, then phase 2 for
the securities in scope. Nothing from the old run is written into the new file. A refresh the user
stopped is not restarted. `ScreenerSync.restart_if_recreated` (called by the status route) only
starts a refresh when none is running, so there are never two at once; if one is running it has
already restarted itself.
