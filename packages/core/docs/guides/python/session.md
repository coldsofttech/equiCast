# Sessions and users

## EquiCast

Open the database once; it is created and brought up to date there, however many sessions follow.

```python
from pathlib import Path

from equicast import EquiCast, default_db_path

ec = EquiCast(Path("equicast.db"))  # a path, or None for default_db_path()
print(ec.path)
```

`default_db_path()` is `<local app data>/ColdSoft Technologies/equiCast/equiCast.db`.

| Method | Returns | Notes |
|---|---|---|
| `EquiCast(path=None)` | | Raises `DatabaseError` if the file cannot be opened or migrated |
| `path` | `Path` | The database file |
| `register(username, password, recovery=None)` | `User` | Does not log in. Raises `UserExistsError`, `ValidationError` |
| `login(username, password)` | `Session` | Raises `InvalidCredentialsError` for an unknown user or wrong password |
| `profiles()` | `list[UserProfile]` | Each account's username and picture, oldest first, for a sign-in screen. Needs no login |
| `guids()` | `list[str]` | Every user's GUID, oldest first. A GUID names that user's cache folders |
| `screener_scope(guid)` | `Scope \| None` | The Screener scope saved by the user with this GUID, for a background refresh that has no session |
| `recovery_questions()` | `tuple[tuple[str, ...], ...]` | One tuple of questions per set; same as `QUESTION_SETS` |
| `recovery_questions_for(username)` | `list[str]` | The questions this user answered |
| `verify_recovery(username, answers)` | `None` | Raises `TooManyAttemptsError` after too many wrong answers |
| `reset_password(username, answers, new_password)` | `None` | Needs the right answers |
| `log_level()` / `set_log_level(level)` | `str` / `None` | See [Errors and logging](errors.md) |
| `delete_logs()` | `None` | Deletes the log files |

Several sessions, for different users, can be open on one `EquiCast` at once.

## Passwords and recovery

```python
from equicast.users import MIN_PASSWORD_LENGTH, QUESTION_SETS  # 8, and 3 sets of questions

# One (question index, answer) pair per set, in order.
ec.register(
    "alice",
    "a long password",
    recovery=[(0, "Bluey"), (2, "Leeds"), (1, "Mum")],
)

questions = ec.recovery_questions_for("alice")
ec.verify_recovery("alice", ["Bluey", "Leeds", "Mum"])
ec.reset_password("alice", ["Bluey", "Leeds", "Mum"], "a new long password")
```

Registering with `recovery` needs exactly one valid question per set and a non-empty answer of at
most 100 characters; otherwise `ValidationError`. Five wrong answers lock a reset for 300 seconds
(`TooManyAttemptsError`). A user with no answers set raises `RecoveryNotSetError`.

## Session

```python
session = ec.login("alice", "a long password")
session.user  # the User, as last read
session.accounts  # Accounts
session.holdings  # Holdings
session.transactions  # Transactions
session.pies  # Pies
session.goals  # Goals; see goals.md
session.watchlists  # Watchlists; see watchlists.md
session.imports  # Imports
session.profile  # Profile
session.logout()
```

Every call acts for the logged-in user, so none takes a user id. After `logout`, or after the user
deletes themselves, every call raises `NotLoggedInError`.

## Profile

| Method | Returns | Notes |
|---|---|---|
| `update(username, first_name, last_name, picture, picture_type)` | `User` | `picture` is bytes or `None`; `picture_type` is `image/png`, `image/jpeg` or `image/webp`, at most 1,000,000 bytes |
| `update_settings(general, market)` | `User` | Takes `GeneralSettings` and `MarketSettings`; see [Choices](choices.md) |
| `change_password(current_password, new_password)` | `None` | The last 3 passwords can't be reused |
| `delete(password)` | `None` | Deletes the user and everything they own, then ends the session |
| `recovery_choices()` | `list[int]` | Indexes of the questions the user answered |
| `set_recovery(recovery)` | `None` | Same shape as in `register` |
| `currency()` | `str` | The default currency |
| `guid()` | `str \| None` | The GUID that names this user's cache folders; `None` once the user is deleted, so read it before `delete` |
| `screener_scope()` | `Scope \| None` | The Screener scope the user saved, or `None` if they never chose one |
| `set_screener_scope(scope)` | `None` | Saves the scope, replacing any earlier one; see the [Screener guide](../../../../screener/docs/guides/python.md) |

```python
from equicast.models import GeneralSettings, MarketSettings

session.profile.update_settings(
    GeneralSettings(
        currency="USD",
        transaction_type="average_cost",
        tax_residency="UK",
        income_tax_band="higher",
    ),
    MarketSettings(
        market_provider="yahoo_finance", news_days=14, default_period="1Y", live_refresh_minutes=10
    ),
)
```

A value outside the lists in [Choices](choices.md) raises `ValidationError`.
