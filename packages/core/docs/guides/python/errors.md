# Errors and logging

## Errors

Every error equiCast raises is an `EquiCastError`, and a vendor or database failure is wrapped so
you never see a raw one.

```python
from equicast.errors import EquiCastError, InvalidCredentialsError

try:
    session = ec.login("alice", "wrong password")
except InvalidCredentialsError:
    ...
except EquiCastError as problem:
    print(problem)
```

| Base | Subclasses |
|---|---|
| `EquiCastError` | `ValidationError` (also a `ValueError`), `DatabaseError`, `PieHoldingInUseError`, `PieNotEmptyError`, `WatchlistPinLimitError`, `WatchlistDefaultError`, `NoAddonsError` |
| `ValidationError` | `LicenseError` |
| `NotFoundError` | `UnknownUserError`, `UnknownAccountError`, `UnknownHoldingError`, `UnknownPieError`, `UnknownImportError`, `UnknownTickerMappingError`, `UnknownGoalError`, `UnknownWatchlistError`, `UnknownWatchlistItemError`, `RecoveryNotSetError` |
| `AlreadyExistsError` | `UserExistsError`, `AccountExistsError`, `HoldingExistsError`, `PieExistsError`, `WatchlistExistsError`, `DuplicateImportError` |
| `AuthenticationError` | `InvalidCredentialsError`, `TooManyAttemptsError`, `NotLoggedInError` |

`equicast.errors` also re-exports the other packages' errors: `MarketDataError` and
`RateLimitError`, `MetricsError` and
`MetricsInputError`, the Screener errors, and `ImportParseError`.

## Logging

The package logs to the `equicast.core` logger and attaches only a `NullHandler`, so it stays quiet
until you choose where records go. Passwords, tokens and bearer values are masked.

```python
from pathlib import Path

from equicast import DEFAULT_LOG_LEVEL, LOG_LEVELS, setup_logging

setup_logging("INFO")  # files in the default log folder
setup_logging("DEBUG", directory=Path("logs"))  # or your own folder
```

`setup_logging(level=DEFAULT_LOG_LEVEL, directory=None)` writes each package's records to its own
file, replaces earlier handlers if called again, and falls back to the console when the folder
can't be written. Call it once, from your application process only. `ec.set_log_level(level)` saves
the level and `ec.log_level()` reads it; `ec.delete_logs()` removes the files.
