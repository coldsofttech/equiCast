"""Request and response models. They define the API contract in the OpenAPI document."""

from equicast_api.schemas.health import HealthResponse, ReadyResponse

__all__ = ["HealthResponse", "ReadyResponse"]
