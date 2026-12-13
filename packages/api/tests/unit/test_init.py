import equicast_api


def test_the_version() -> None:
    assert equicast_api.__version__ == "0.1.0"


def test_the_package_has_a_docstring() -> None:
    assert equicast_api.__doc__
