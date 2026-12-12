# Security

How the repository is protected, and how the equiCast packages protect passwords, local data and the machine they run on. To report a vulnerability, see [SECURITY.md](../../../SECURITY.md).

## Packages

| Package | Protects | Notes |
| --- | --- | --- |
| core (`equicast`) | passwords, security answers, the local database, logs | [Core](#core) |
| market (`equicast.market`) | requests to Yahoo Finance, the optional disk cache | [Market](#market) |
| screener (`equicast.screener`) | its local database and background refresh | [Screener](#screener) |

## Core

### Accounts and passwords

- **Passwords are hashed, never stored.** They are hashed with salted scrypt from the standard library (a fresh random salt per password) and compared in constant time. Passwords must be at least 8 characters.
- **Security answers are hashed the same way.** Answers are normalized (case and outer spaces ignored) before hashing, and only the hash and salt are stored. Answers have a maximum length.
- **Reset attempts are limited.** Repeated wrong security answers lock the password reset for a period (5 minutes by default).

### Local data

- **Everything stays on the computer.** Each user has one SQLite file, created and migrated on first use. Nothing is sent to a server.
- **No raw SQL from input.** Tables and queries go through SQLAlchemy, and callers see `equicast.errors` subclasses, never database errors or query text.

### Logs

Log records go to a rotating file per package, set up by the API. Never log a password, security answer or recovery phrase.

## Integrations (`equicast.integrations`)

The importers read files the user chooses, which may be malformed or hand-edited. They validate each row and report the rows that could not be used instead of failing silently or guessing. They make no network calls.

## Market

- **Requests go through one place.** Quotes, history, dividends, news and profiles come from Yahoo Finance via the optional `yfinance` extra, with paced and retried requests and clear errors when data can't be fetched.
- **No credentials.** The package asks for no keys or passwords and stores none.
- **The cache holds public market data only.** The optional disk cache (the `cache` extra) is off unless installed and used, and keeps no account data.

## Add-ons and licenses

- **Add-ons run as part of equiCast.** They are found among the installed packages, and in any folder passed to `use_addons_dir`, so only pass a folder you trust.
- **The license stays on the device.** It is kept in `license.json` beside the default database. Asking for one only builds a message with this device's ID; equiCast sends nothing.

## Screener

The screener keeps a local SQLite copy of public market figures and refreshes it in the background through the market package. It holds no account data, and database access goes through SQLAlchemy, as in core.

## Not included

The libraries do not sandbox anything: they run with the permissions of the program using them. Market data comes from a third party and is not verified. The local database file is not encrypted, so protect the computer and its folders as you would any personal financial data.

## Supply chain

The runtime dependencies are small: core uses `alembic`, `diskcache`, `sqlalchemy` and `yfinance`; the market data and the screener, now part of core, use the same. Dependabot covers the repository's dependencies, [audit.yml](../../../.github/workflows/audit.yml) audits the locked dependencies with `pip-audit` weekly, [security.yml](../../../.github/workflows/security.yml) runs Semgrep once per package, and [dependency review](../../../.github/workflows/dependency-review.yml) blocks vulnerable additions on pull requests. The lock file is committed.

## Rules to keep

- Keep every protection on unless the maintainer says otherwise, and document a new one here.
- Never log or show a password, security answer or token.
- Never build SQL from text; use SQLAlchemy.
- Explain any `# noqa` or `# nosemgrep` with a reason in the comment.
