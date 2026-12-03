from equicast_desktop.errors import UiUnavailableError


def test_ui_unavailable_is_a_runtime_error() -> None:
    assert issubclass(UiUnavailableError, RuntimeError)
    assert str(UiUnavailableError("needs Windows")) == "needs Windows"
