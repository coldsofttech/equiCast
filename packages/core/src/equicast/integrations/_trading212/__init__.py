"""The Trading 212 History export (Settings, History, Export, with Orders included)."""

from equicast.integrations._provider import ImportProvider
from equicast.integrations._trading212._parser import parse_trading212


def _matches(present: set[str]) -> bool:
    from equicast.integrations._config import _load

    columns = _load()["trading212"]["columns"]
    return columns["names"]["action"] in present and not present.isdisjoint(columns["time"])


TRADING212 = ImportProvider(
    name="trading212",
    label="Trading 212",
    kind="trades",
    parse=parse_trading212,
    matches=_matches,
)

__all__ = ["TRADING212", "parse_trading212"]
