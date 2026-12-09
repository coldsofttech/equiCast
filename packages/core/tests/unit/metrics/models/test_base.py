import pytest

from equicast.metrics._models import Metric
from equicast.metrics._models._base import Metric as BaseMetric


class Double(Metric[int, int]):
    def calculate(self, data: int) -> int:
        return data * 2


def test_metric_cannot_be_created_without_calculate() -> None:
    with pytest.raises(TypeError, match="calculate"):
        Metric()  # type: ignore[abstract]


def test_a_subclass_without_calculate_cannot_be_created() -> None:
    class Incomplete(Metric[int, int]):
        pass

    with pytest.raises(TypeError, match="calculate"):
        Incomplete()  # type: ignore[abstract]


def test_a_subclass_with_calculate_works() -> None:
    assert Double().calculate(4) == 8


def test_one_instance_can_be_reused() -> None:
    metric = Double()

    assert [metric.calculate(1), metric.calculate(2)] == [2, 4]


def test_the_package_exports_the_base_class() -> None:
    assert Metric is BaseMetric
