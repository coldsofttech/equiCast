"""How often a dividend is paid."""

from dataclasses import dataclass

from equicast_metrics.models import Metric


@dataclass(frozen=True)
class DividendFrequency(Metric[int, str | None]):
    """Names how often a dividend is paid from the number of payments in the last year."""

    def calculate(self, data: int) -> str | None:
        if data < 0:
            from equicast_metrics.errors import MetricsInputError

            raise MetricsInputError(f"payments must be 0 or more, got {data}")
        if data >= 10:
            return "Monthly"
        if data >= 3:
            return "Quarterly"
        if data == 2:
            return "Semi-annual"
        if data == 1:
            return "Annual"
        return None
