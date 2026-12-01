"""The base class every figure builds on."""

from abc import ABC, abstractmethod


class Metric[Data, Result](ABC):
    """A figure calculated from some data. Settings go in the constructor, so one instance can
    be reused on any number of price histories."""

    @abstractmethod
    def calculate(self, data: Data) -> Result:
        """Return the figure, or ``None`` where it cannot be measured."""
