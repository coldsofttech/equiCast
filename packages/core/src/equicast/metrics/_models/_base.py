"""The base class every figure builds on."""

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

_Data = TypeVar("_Data")
_Result = TypeVar("_Result")


class Metric(ABC, Generic[_Data, _Result]):
    """A figure calculated from some data. Settings go in the constructor, so one instance can
    be reused on any number of price histories."""

    @abstractmethod
    def calculate(self, data: _Data) -> _Result:
        """Return the figure, or ``None`` where it cannot be measured."""
