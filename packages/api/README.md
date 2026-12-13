# equicast-api

The HTTP API of equiCast. It serves accounts, holdings, pies, watchlists, settings, logs and market data
(the Screener and instruments) over a versioned REST interface, so a client never needs to know how
equiCast stores or fetches anything. It runs on its own, and the same routes are mounted inside the
equiCast window.

## What it does

- **One API for the whole app**: sign-in and account recovery, users and their accounts, holdings,
  pies, watchlists, goals, ISIN lookups, settings, logs, and market search, prices, news and Screener data.
- **Closed by default**: requests need an API key in the `X-API-Key` header, and the API refuses
  to start without a key unless authentication is switched off on purpose.
- **Sign in once**: `POST /api/v1/auth/login` returns a token, sent as `Authorization: Bearer` on
  the signed-in user's routes under `/api/v1/users/me`. It ends after 30 idle minutes, on sign-out,
  when the account is deleted, and for other sessions when the password changes.
- **Risk levels**: each holding, pie and account gets a level from 1 to 7, worked out from past
  price movements. It is guidance, not advice.
- **Plain errors**: every error is a problem-details response (`application/problem+json`).
- **A described contract**: the API is documented in `docs/openapi.json`, and `/docs` and `/redoc`
  can be switched on for local use.
- **Safe defaults**: it listens on `127.0.0.1`, limits the size of a request and sets security
  headers on every response.

## Install

The API package is part of the equiCast workspace. From the repository root, `uv sync` installs it
with the rest. It needs Python 3.14 or newer.

## Run it inside another app

`embedded_api` runs the API in a host that serves it and authenticates every request itself, as the
equiCast window does. Errors, the request size limit and request logging work as when it runs alone. It switches the API key check off, so don't use it without that
protection.

```python
from equicast_api import embedded_api

with embedded_api() as api:
    app.include_router(api.router, prefix="/api")
    api.install(app)
    ...  # serve app until it closes
```

## Run it

```bash
cp packages/api/.env.example .env   # set EQUICAST_API_API_KEYS, or EQUICAST_API_AUTH_MODE=none
uv run python -m equicast_api       # http://127.0.0.1:8000
```

Then call it with your key:

```bash
curl -H "X-API-Key: change-me" http://127.0.0.1:8000/api/v1/whoami
```

`/health` and `/ready` need no key.

## Settings

Settings are read from `EQUICAST_API_*` environment variables or a `.env` file. The most useful:

| Variable | Default | Purpose |
| --- | --- | --- |
| `EQUICAST_API_HOST` | `127.0.0.1` | Address to listen on |
| `EQUICAST_API_PORT` | `8000` | Port to listen on |
| `EQUICAST_API_AUTH_MODE` | `api_key` | `api_key`, or `none` for local development only |
| `EQUICAST_API_API_KEYS` | none | Accepted keys, as a JSON list |
| `EQUICAST_API_SESSION_IDLE_MINUTES` | `30` | Minutes without a request before a sign-in expires |
| `EQUICAST_API_DOCS_ENABLED` | `false` | Serve `/docs`, `/redoc` and `/openapi.json` |

The full list, the endpoints and the security notes are in the repository's `docs/api.md` and
`docs/security.md`.

## More

- [Changelog](CHANGELOG.md)

Licensed under Apache-2.0.
