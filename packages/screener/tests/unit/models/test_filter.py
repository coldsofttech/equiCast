import dataclasses

import pytest

from equicast_screener._models import (
    ScreenFilter,
)


def test_screen_filter_defaults() -> None:
    screen = ScreenFilter()

    assert screen.instrument_type == "EQUITY"
    assert screen.sort == "market_cap"
    assert screen.ascending is False
    assert screen.include_duplicates is False
    assert (screen.offset, screen.size) == (0, 25)


def test_screen_filter_leaves_bounds_unset() -> None:
    screen = ScreenFilter()

    unset = [
        f.name
        for f in dataclasses.fields(screen)
        if f.name
        not in {"instrument_type", "include_duplicates", "sort", "ascending", "offset", "size"}
    ]
    assert all(getattr(screen, name) is None for name in unset)


def test_screen_filter_equal_when_same_values() -> None:
    assert ScreenFilter(region="US", size=10) == ScreenFilter(region="US", size=10)
    assert ScreenFilter(region="US") != ScreenFilter(region="GB")


def test_screen_filter_is_hashable() -> None:
    assert len({ScreenFilter(), ScreenFilter()}) == 1


@pytest.mark.parametrize(
    "instance",
    [ScreenFilter()],
)
def test_screen_filter_is_frozen(instance: object) -> None:
    field = dataclasses.fields(instance)[0].name  # type: ignore[arg-type]

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, field, "changed")
