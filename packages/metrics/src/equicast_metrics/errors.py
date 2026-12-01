"""The errors equicast-metrics raises."""


class MetricsError(Exception):
    """Base of every error equicast-metrics raises."""


class MetricsInputError(MetricsError, ValueError):
    """Raised when a figure is given a setting or a value it cannot work with."""
