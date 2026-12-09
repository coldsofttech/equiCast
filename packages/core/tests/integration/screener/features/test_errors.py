from pathlib import Path

import pytest

from equicast.errors import (
    InvalidPageError,
    InvalidRangeError,
    InvalidRefreshModeError,
    InvalidScopeError,
    InvalidSortError,
    InvalidThreadsError,
    InvalidTypeError,
    ScreenerDatabaseError,
    ScreenerInputError,
)
from equicast.screener import Scope, ScopeRule, ScreenerStore, ScreenFilter

from .conftest import make_sync

BAD_SCOPE = Scope(rules=(ScopeRule("colour", ("red",)),))


@pytest.mark.parametrize(
    ("criteria", "error"),
    [
        (ScreenFilter(instrument_type="BOND"), InvalidTypeError),
        (ScreenFilter(sort="colour"), InvalidSortError),
        (ScreenFilter(size=0), InvalidPageError),
        (ScreenFilter(offset=-1), InvalidPageError),
        (ScreenFilter(price_min=2.0, price_max=1.0), InvalidRangeError),
        (ScreenFilter(scope=BAD_SCOPE), InvalidScopeError),
    ],
)
def test_a_bad_screen_raises_its_own_input_error(
    store: ScreenerStore, criteria: ScreenFilter, error: type[ScreenerInputError]
) -> None:
    with pytest.raises(error):
        store.query(criteria)


def test_bad_settings_raise_their_own_input_error(store: ScreenerStore) -> None:
    sync = make_sync(store, [], [])

    with pytest.raises(InvalidRefreshModeError):
        sync.set_refresh_mode("hourly")
    with pytest.raises(InvalidThreadsError):
        sync.set_threads(-1)
    with pytest.raises(InvalidScopeError):
        store.scope_impact(BAD_SCOPE)


def test_a_file_that_cannot_be_opened_raises_a_database_error(tmp_path: Path) -> None:
    with pytest.raises(ScreenerDatabaseError):
        ScreenerStore(tmp_path).search("a", 1)
