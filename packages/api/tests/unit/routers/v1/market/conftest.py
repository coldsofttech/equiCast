"""Every market route needs a signed-in user."""

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable


@pytest.fixture(autouse=True)
def _signed_in(request: pytest.FixtureRequest, make_user: Callable[..., object]) -> None:
    """Sign a user in, unless the module builds its own app."""
    if "_client" not in vars(request.module):
        make_user()
