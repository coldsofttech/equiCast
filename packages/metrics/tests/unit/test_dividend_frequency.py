import pytest

from equicast_metrics import DividendFrequency, Metric
from equicast_metrics._errors import MetricsInputError


def test_it_is_a_metric() -> None:
    assert isinstance(DividendFrequency(), Metric)


@pytest.mark.parametrize(
    ("payments", "name"),
    [
        (1, "Annual"),
        (2, "Semi-annual"),
        (3, "Quarterly"),
        (4, "Quarterly"),
        (5, "Quarterly"),
        (9, "Quarterly"),
        (10, "Monthly"),
        (12, "Monthly"),
        (52, "Monthly"),
    ],
)
def test_the_name_follows_the_number_of_payments(payments: int, name: str) -> None:
    assert DividendFrequency().calculate(payments) == name


def test_no_payments_gives_none() -> None:
    assert DividendFrequency().calculate(0) is None


@pytest.mark.parametrize("payments", [-1, -12])
def test_a_negative_count_is_rejected(payments: int) -> None:
    with pytest.raises(MetricsInputError, match=f"got {payments}"):
        DividendFrequency().calculate(payments)


def test_the_rejection_is_a_value_error() -> None:
    with pytest.raises(ValueError, match="0 or more"):
        DividendFrequency().calculate(-1)


def test_one_instance_works_on_many_counts() -> None:
    frequency = DividendFrequency()

    assert [frequency.calculate(n) for n in (0, 1, 4)] == [None, "Annual", "Quarterly"]


def test_two_instances_are_equal() -> None:
    assert DividendFrequency() == DividendFrequency()
