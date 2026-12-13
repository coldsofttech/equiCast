import dataclasses

import pytest

from equicast.screener._models import (
    _Lookup,
)


def test_lookup_assumes_market_cap_is_known() -> None:
    assert _Lookup("AAPL", website=True, growth=True).sized is True


@pytest.mark.parametrize(
    "instance",
    [_Lookup("A", website=True, growth=False)],
)
def test_lookup_is_frozen(instance: object) -> None:
    field = dataclasses.fields(instance)[0].name  # type: ignore[arg-type]

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, field, "changed")
