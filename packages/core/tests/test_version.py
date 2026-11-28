import equicast


def test_version_is_defined() -> None:
    assert isinstance(equicast.__version__, str)
