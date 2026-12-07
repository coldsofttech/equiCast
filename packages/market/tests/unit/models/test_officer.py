import pytest

from equicast_market._models import Officer


def test_officer_holds_name_and_role() -> None:
    officer = Officer("Jane Doe", "CEO")
    assert (officer.name, officer.role) == ("Jane Doe", "CEO")


def test_officer_requires_both_fields() -> None:
    with pytest.raises(TypeError):
        Officer("Jane Doe")  # type: ignore[call-arg]
