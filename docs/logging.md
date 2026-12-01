# Logging

How equiCast writes its logs. The user-facing summary is in the [README](../README.md#usage).

## Files

Logs live in `%LOCALAPPDATA%\ColdSoft Technologies\equiCast\logs`, next to the cache. There is one
file per package:

| Logger | Used by | File |
| --- | --- | --- |
| `equicast.core` | core | `core.log` |
| `equicast.market` | market | `market.log` |
| `equicast.metrics` | metrics | `metrics.log` |
| `equicast.screener` | screener | `screener.log` |
| `equicast.api` | API, plus `uvicorn` and `fastapi` | `api.log` |
| `equicast.desktop` | React UI entries sent to `POST /api/v1/logs` | `api.log` |

- There is no `desktop.log`: the UI's entries go to `api.log` under `equicast.desktop`.
- Any other logger under `equicast.*` is written to `core.log`. `yfinance` and `urllib3` are held at
  `WARNING` and also go to `core.log`.
- If the folder cannot be written, records go to the console and the app still starts.

Each file rotates at 10 MB and keeps 4 backups (`core.log.1` to `core.log.4`).

## Format

```
2026-11-30 14:02:11 | WARNING | equicast.market | message
```

A traceback follows the message. A redaction filter masks `password=…`, `token: …`, `Bearer …` and
other long token-like strings in the message and the traceback. Request bodies, credentials, API
keys and portfolio contents are not logged; request lines hold the method, path and status only.

## Levels

- Market, metrics and screener are fixed at `WARNING` and above.
- Core, the API and the React UI follow one global level: `WARNING` (default), `INFO` or `DEBUG`.
  It is stored in the `app_settings` table of `equiCast.db`, is the same for every account, and
  applies at once, with no restart.

## Who writes the files

- The market, metrics and screener packages are libraries. They create their logger by name
  (`logging.getLogger("equicast.market")`), add a `NullHandler` and never configure logging.
- `equicast.setup_logging(level)` attaches the file handlers. It is called only by
  `equicast_api.logs.start_logging()`, which `equicast_api.__main__.serve()` and the desktop
  `run_ui()` call once. The API process is the only writer, so rotation never clashes on Windows.
  The server runs one worker with no reload. Scripts, tests and the CLI never attach file handlers.
- The desktop shell logs nothing itself.

## What is logged

- **market, metrics, screener:** retries and failures of Yahoo calls (with ticker), failed icon and
  image fetches, skipped tickers, `cache.db` errors, and refresh failures with the phase.
- **core:** failed database opens or migrations, failed community list refreshes and saves, missing
  exchange rates. Cache resets are logged at `INFO`.
- **api:** unhandled exceptions, failed API-key checks, failed sign-ins and password recovery, and a
  line per request (`INFO`, or `WARNING` for a 5xx).
- **desktop:** error boundary, `window.onerror`, unhandled promise rejections and failed API calls
  (endpoint and status only).

## React log shipping

The UI posts entries to `POST /api/v1/logs` through `src/logger.js`, which exposes `error`, `warn`
and `info`. `info` only prints to the browser console in development. The endpoint:

- accepts `WARNING`, `ERROR` and `CRITICAL` only;
- limits a message to 2,000 characters, a stack to 8,000 and a source to 200;
- allows 60 entries a minute, then answers 429;
- puts the message on one line and redacts token-like strings.

The UI drops a repeat of the same message within 5 seconds and keeps no offline buffer.

## Settings endpoints

| Endpoint | Purpose |
| --- | --- |
| `GET /api/v1/logs/level` | The current level and the choices |
| `PUT /api/v1/logs/level` | Change the level (`WARNING`, `INFO` or `DEBUG`) |
| `DELETE /api/v1/logs` | Remove the backups and empty the active files |

Deleting closes the handlers first, because Windows locks open files; they reopen on the next
record. App settings in the UI has a **Logs** card for both.
