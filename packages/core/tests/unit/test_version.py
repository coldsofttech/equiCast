from __future__ import annotations

import equicast


def test_version_is_defined() -> None:
    assert isinstance(equicast.__version__, str)
