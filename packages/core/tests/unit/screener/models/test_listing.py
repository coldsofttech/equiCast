import dataclasses

import pytest

from equicast.screener._models import (
    Listing,
)


def test_listing_defaults() -> None:
    listing = Listing("AAPL", "Apple", "EQUITY")

    assert (listing.exchange, listing.region, listing.currency) == ("", "", "")


@pytest.mark.parametrize(
    "instance",
    [Listing("A", "Name", "EQUITY")],
)
def test_listing_is_frozen(instance: object) -> None:
    field = dataclasses.fields(instance)[0].name  # type: ignore[arg-type]

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, field, "changed")
