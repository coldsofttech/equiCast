import equicast_package


def test_version_is_defined() -> None:
    assert isinstance(equicast_package.__version__, str)
