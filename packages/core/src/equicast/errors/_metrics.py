"""The errors the metrics raise."""

from __future__ import annotations

from equicast.errors._base import EquiCastError


class MetricsError(EquiCastError):
    """Base of every error the metrics raise."""


class MetricsInputError(MetricsError, ValueError):
    """Raised when a figure is given a setting or a value it cannot work with."""
